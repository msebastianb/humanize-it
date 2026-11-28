#!/usr/bin/env python3
"""Run the PoC detector on the demo files: raw (official) vs humanized."""
import json
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

HERE = Path(__file__).resolve().parent
MODEL = HERE / "model"

tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)
model.eval()
dev = "mps" if torch.backends.mps.is_available() else "cpu"
model.to(dev)
print(f"device={dev}", flush=True)

files = ["text1_raw.txt", "text1_humanized.txt", "text2_raw.txt", "text2_humanized.txt"]
out = {}
with torch.no_grad():
    for f in files:
        t = (HERE / f).read_text(encoding="utf-8")
        enc = tok(t, truncation=True, max_length=512, return_tensors="pt").to(dev)
        logits = model(**enc).logits[0]
        p = torch.softmax(logits, dim=-1)
        p_machine = float(p[1])
        pred = "machine" if p_machine > 0.5 else "human"
        out[f] = {"p_machine": round(p_machine, 4), "predicted": pred}
        print(f"{f}: P(machine)={p_machine:.4f} -> {pred}", flush=True)

json.dump(out, open(HERE / "detector_scores.json", "w"), indent=2)
print("saved detector_scores.json")
