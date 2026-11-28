#!/usr/bin/env python3
"""Blind A/B naturalness judgment between two versions of the same text.

The judge is any local OpenAI-compatible LLM endpoint (default: Inkling-2-Mini
on port 8020). Each pair is presented in both orders (A/B and B/A) to control
for position bias; the mapping back to raw/humanized happens after parsing.

Usage:
    python3 blind_judge.py raw.txt humanized.txt [--base-url URL] [--model M] [--runs 2] [--cmd 'copilot -p --silent']
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
import urllib.request
from pathlib import Path

PROMPT = """Sei un redattore madrelingua italiano. Ti mostro due versioni dello stesso testo, A e B. Non sai da chi o da cosa sono state scritte: giudica solo come suonano.
Quale delle due suona più naturale, come se l'avesse scritta una persona in carne e ossa (tono, ritmo, scelte di parole)?
Rispondi ESATTAMENTE in questo formato, senza altro:
SCELTA: A
MOTIVO: <due o tre frasi>

TESTO A:
{a}

TESTO B:
{b}"""


def call(base_url: str, model: str, prompt: str, temperature: float = 0.0) -> tuple[str, str]:
    """Return (text_to_parse, finish_reason).

    Thinking models write CoT into reasoning_content and the answer into
    content; if the budget runs out mid-thinking the visible content can be
    empty, so fall back to reasoning_content.
    """
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": 3000,
    }).encode()
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.load(r)
    ch = data["choices"][0]
    msg = ch.get("message", {})
    content = (msg.get("content") or "").strip()
    reasoning = (msg.get("reasoning_content") or "").strip()
    return (content or reasoning), ch.get("finish_reason", "?")


def call_via_cmd(cmd: str, prompt: str) -> tuple[str, str]:
    """Run an external judge CLI with the prompt as last argument (e.g. GitHub
    Copilot CLI: `copilot -p --silent`). JSON-wrapped output is unwrapped when
    detected."""
    argv = shlex.split(cmd) + [prompt]
    p = subprocess.run(argv, capture_output=True, text=True, timeout=900)
    out = (p.stdout or "").strip()
    finish = "cli"
    if out.startswith("{"):
        try:
            data = json.loads(out)
            if isinstance(data, dict) and "result" in data:
                model = ",".join((data.get("modelUsage") or {}).keys())
                finish = f"cli:{model}" if model else "cli"
                out = str(data.get("result") or "")
        except Exception:
            pass
    if not out and p.stderr:
        out = p.stderr.strip()
    return out, finish


def judge_once(base_url: str, model: str, text_a: str, text_b: str, tag: str, cmd: str | None = None) -> dict:
    prompt = PROMPT.format(a=text_a, b=text_b)
    if cmd:
        out, finish = call_via_cmd(cmd, prompt)
    else:
        out, finish = call(base_url, model, prompt)
    m = re.search(r"SCELTA\s*:?\s*\**\s*([AB])\b", out, re.IGNORECASE)
    motivo = ""
    mm = re.search(r"MOTIVO:\s*(.+)", out, re.IGNORECASE | re.DOTALL)
    if mm:
        motivo = " ".join(mm.group(1).split())[:400]
    choice = m.group(1).upper() if m else None
    print(f"[{tag}] scelta={choice or 'NON PARSATA'} (finish={finish})")
    if motivo:
        print(f"         motivo: {motivo[:220]}")
    if choice is None:
        print(f"         raw[:300]: {' '.join(out[:300].split())}")
    return {"tag": tag, "choice": choice, "motivo": motivo, "finish": finish, "raw": out[:4000]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", help="original (machine) text")
    ap.add_argument("humanized", help="humanized text")
    ap.add_argument("--base-url", default="http://127.0.0.1:8020/v1")
    ap.add_argument("--model", default="Inkling-2-Mini-UD-Q4_K_XL")
    ap.add_argument("--runs", type=int, default=2, help="runs per order")
    ap.add_argument("--cmd", default=None, help="external judge CLI; the prompt is appended as last argument")
    args = ap.parse_args()

    raw = Path(args.raw).read_text(encoding="utf-8")
    hum = Path(args.humanized).read_text(encoding="utf-8")
    name = Path(args.humanized).stem

    results = []
    tally_hum = tally_raw = 0
    for i in range(args.runs):
        # order 1: A=raw, B=humanized  -> SCELTA B means humanized preferred
        r1 = judge_once(args.base_url, args.model, raw, hum, f"{name} run{i+1} A=raw/B=hum", cmd=args.cmd)
        results.append(r1)
        # order 2: A=humanized, B=raw  -> SCELTA A means humanized preferred
        r2 = judge_once(args.base_url, args.model, hum, raw, f"{name} run{i+1} A=hum/B=raw", cmd=args.cmd)
        results.append(r2)
        if r1["choice"] == "B":
            tally_hum += 1
        elif r1["choice"] == "A":
            tally_raw += 1
        if r2["choice"] == "A":
            tally_hum += 1
        elif r2["choice"] == "B":
            tally_raw += 1

    total = tally_hum + tally_raw
    print()
    print(f"== {name}: versioni giudicate ==")
    print(f"umanizzato preferito: {tally_hum}/{total}   |   originale preferito: {tally_raw}/{total}"
          + (f"   (non parse: {2*args.runs - total})" if total != 2 * args.runs else ""))
    out_path = Path(args.humanized).parent / "blind_judge_results.json"
    prev = []
    if out_path.exists():
        try:
            prev = json.loads(out_path.read_text())
        except Exception:
            prev = []
    out_path.write_text(json.dumps(prev + [{"pair": name, "results": results}], ensure_ascii=False, indent=2))
    print(f"(dettagli salvati in {out_path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
