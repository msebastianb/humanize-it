#!/usr/bin/env python3
"""Compare two Italian texts on human-likeness proxies (the skill's own metrics).

Usage:
    python3 compare.py a.txt b.txt [--json]

Prints an aligned, axis-by-axis comparison of the deterministic metrics behind
Audit mode, with a per-axis verdict on which text reads "more human".

Honesty note: this is a checklist-style proxy, not a detector. For statistical
evidence of human-likeness use an MGT detector (see the repo's eval/).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from humanize_metrics import analyze, cleanliness_score  # noqa: E402

# (label, key, formatter, direction)  direction: "+" higher=more human, "-" lower=more human, "~" informative only
ROWS = [
    ("CLEANLINESS", "cleanliness", lambda v: f"{v}/100", "+"),
    ("hard bans", "hard_bans", str, "-"),
    ("markers", "markers", str, "-"),
    ("rhythm CV (burstiness)", "cv", lambda v: f"{v:.3f}", "+"),
    ("sentence min/mean/max (words)", "sent", lambda v: v, "~"),
    ("nominalizations", "nominal_ratio", lambda v: f"{v*100:.1f}%", "-"),
    ("pro-drop (subj. pronouns /100w)", "pron_100w", lambda v: f"{v:.2f}", "-"),
    ("clitics ci/ne", "clitics", str, "~"),
    ("em-dashes", "em_dashes", str, "-"),
    ("words", "words", str, "~"),
]


def metrics_for(text: str) -> dict:
    rep = analyze(text)
    sc = cleanliness_score(rep)
    return {
        "cleanliness": sc.score,
        "hard_bans": rep.hard_ban_count,
        "markers": rep.marker_count,
        "cv": rep.rhythm.cv_len,
        "sent": f"{rep.rhythm.min_len}/{rep.rhythm.mean_len}/{rep.rhythm.max_len}",
        "nominal_ratio": rep.morph.nominal_ratio,
        "pron_100w": rep.morph.pronoun_per_100w,
        "clitics": rep.morph.clitics_ci_ne,
        "em_dashes": rep.rhythm.em_dash,
        "words": rep.morph.words,
    }


def num(d: dict, key: str, value):
    """Return a comparable number for verdicts (parse composites)."""
    v = d[key]
    if key == "sent":
        return float(v.split("/")[1])  # mean length: not a verdict axis anyway
    return float(v)


def main() -> int:
    ap = argparse.ArgumentParser(description="Compare two texts on human-likeness proxies")
    ap.add_argument("a", help="first text file")
    ap.add_argument("b", help="second text file")
    ap.add_argument("--json", action="store_true", help="also print raw JSON")
    args = ap.parse_args()

    ta = Path(args.a).read_text(encoding="utf-8")
    tb = Path(args.b).read_text(encoding="utf-8")
    ma, mb = metrics_for(ta), metrics_for(tb)

    name_a, name_b = Path(args.a).name, Path(args.b).name
    w = max(len(label) for label, *_ in ROWS)
    col = max(len(name_a), len(name_b), 8) + 2
    print(f"=== compare: {name_a} vs {name_b} ===")
    print(f"{'metric'.ljust(w)}  {name_a.ljust(col)}  {name_b.ljust(col)}  verdict")
    wins = {"A": 0, "B": 0, "=": 0}
    for label, key, fmt, direction in ROWS:
        va, vb = fmt(ma[key]), fmt(mb[key])
        if direction == "~":
            verdict = "~"
        else:
            na, nb = num(ma, key, va), num(mb, key, vb)
            if na == nb:
                verdict = "="
                wins["="] += 1
            else:
                better_is_a = (na > nb) if direction == "+" else (na < nb)
                verdict = "A" if better_is_a else "B"
                wins[verdict] += 1
        print(f"{label.ljust(w)}  {str(va).ljust(col)}  {str(vb).ljust(col)}  {verdict}")
    compared = wins["A"] + wins["B"] + wins["="]
    print()
    print(f"axis wins: {name_a} {wins['A']}  |  {name_b} {wins['B']}  |  ties {wins['=']}  (of {compared} comparable axes)")
    print("legend: A/B = more human-like on that axis; ~ = informative only; = = tie")
    print("note: checklist-style proxy, not a detector. For statistical evidence see eval/RESULTS.md in the repo.")
    if args.json:
        print(json.dumps({"a": ma, "b": mb, "wins": wins}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
