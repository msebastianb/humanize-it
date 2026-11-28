#!/usr/bin/env python3
"""PoC detector v2 - bucketed batches (length-sorted), manual loop, verbose logging.

Same recipe as train.py (UmBERTo, 1 epoch, 512 tok, lr 2e-5). v2 exists because
the DataLoader version (v1) stalled on MPS around step ~100 (process idle, no
progress). Bucketing keeps step shape uniform, removes the DataLoader, logs a
line every 25 steps. Output is tee'd to train_v2.log.
"""
import csv
import json
import random
import time
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "model"
MODEL_NAME = "Musixmatch/umberto-commoncrawl-cased-v1"
MAX_LEN = 512
BATCH = 8
LR = 2e-5
SEED = 42
VAL_N = 2000
TEST_SLICE = 1000

csv.field_size_limit(100 * 1024 * 1024)


def load_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append((row["text"], int(row["label"])))
    return rows


def make_batches(rows, bs, shuffle=True):
    """Sort by length (char proxy) then chunk: homogeneous, cheap batches."""
    s = sorted(rows, key=lambda x: len(x[0]))
    chunks = [s[i:i + bs] for i in range(0, len(s), bs)]
    if shuffle:
        random.shuffle(chunks)
    return chunks


def main():
    t0 = time.time()
    random.seed(SEED)
    torch.manual_seed(SEED)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"device={dev}", flush=True)

    rows = load_csv(DATA / "trainA.csv")
    random.shuffle(rows)
    val_rows, train_rows = rows[:VAL_N], rows[VAL_N:]
    test_rows = load_csv(DATA / "testA_labels.csv")
    random.shuffle(test_rows)
    test_rows = test_rows[:TEST_SLICE]
    print(f"train={len(train_rows)} val={len(val_rows)} test_slice={len(test_rows)}", flush=True)

    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2).to(dev)

    def collate(batch_rows):
        feats = [tok(t, truncation=True, max_length=MAX_LEN) for t, _ in batch_rows]
        padded = tok.pad(feats, padding=True, return_tensors="pt")
        padded = {k: v.to(dev) for k, v in padded.items()}
        padded["labels"] = torch.tensor([y for _, y in batch_rows], dtype=torch.long).to(dev)
        return padded

    train_batches = make_batches(train_rows, BATCH, shuffle=True)
    steps = len(train_batches)
    print(f"steps={steps}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    sched = torch.optim.lr_scheduler.LinearLR(opt, start_factor=1.0, end_factor=0.1, total_iters=steps)

    model.train()
    tstep = time.time()
    for step, batch_rows in enumerate(train_batches, 1):
        batch = collate(batch_rows)
        out = model(**batch)
        out.loss.backward()
        opt.step()
        sched.step()
        opt.zero_grad(set_to_none=True)
        if step % 25 == 0 or step == 1:
            now = time.time()
            sps = 25 / (now - tstep) if step > 1 else 0.0
            elapsed = now - t0
            eta = ((steps - step) / sps / 60) if sps else float("nan")
            mem = torch.mps.current_allocated_memory() / 1e9 if dev == "mps" else 0.0
            print(f"step {step}/{steps} loss={out.loss.item():.4f} "
                  f"{sps:.1f} step/s elapsed={elapsed/60:.1f}m eta={eta:.1f}m mps={mem:.2f}GB", flush=True)
            tstep = now
        if step % 500 == 0 and dev == "mps":
            torch.mps.empty_cache()

    model.eval()

    def evaluate(rows_, name):
        correct = tot = 0
        with torch.no_grad():
            for batch_rows in make_batches(rows_, 32, shuffle=False):
                batch = collate(batch_rows)
                pred = model(**batch).logits.argmax(-1)
                correct += (pred == batch["labels"]).sum().item()
                tot += len(pred)
        acc = correct / tot
        print(f"{name}_acc={acc:.4f} (n={tot})", flush=True)
        return acc

    val_acc = evaluate(val_rows, "val")
    test_acc = evaluate(test_rows, "official_test_slice")

    OUT.mkdir(exist_ok=True)
    model.save_pretrained(OUT)
    tok.save_pretrained(OUT)
    json.dump({
        "base_model": MODEL_NAME, "epochs": 1, "max_len": MAX_LEN, "lr": LR,
        "n_train": len(train_rows), "val_acc": val_acc, "test_slice_acc": test_acc,
        "test_slice_n": len(test_rows), "seed": SEED,
        "recipe": "v2: bucketed batches, manual loop",
    }, open(HERE / "metrics.json", "w"), indent=2)
    print(f"done in {(time.time()-t0)/60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
