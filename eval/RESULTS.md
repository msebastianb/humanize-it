# Evaluation (PoC): humanize-it vs a DeSegMa-IT detector

**What it measures.** Whether rewriting an Italian machine-generated text with the skill changes the probability that a detector — trained on the official [DeSegMa-IT](https://desegma.github.io/) (EVALITA 2026) data — still flags it as machine-generated.

**Status.** Proof of concept: 2 texts, 1 detector, 1 run. Not a study.

## Setup

- **Detector**: UmBERTo (`Musixmatch/umberto-commoncrawl-cased-v1`) fine-tuned for 1 epoch on the official SubTask A training set (31,138 texts; 2,000 held out for validation). Batch 8, max 512 tokens, lr 2e-5, Apple MPS. Single-pass PoC recipe: no hyperparameter search (the winning system at EVALITA 2026 scored 0.9458 accuracy).
- **Detector accuracy**: 0.9990 on held-out validation; **0.9560 on a 1,000-text slice of the official labeled test set**.
- **Sample**: 2 machine-generated texts from the official test set (`testA_labels.csv`, rows 5 and 6839 — see `texts/picks.json`), humanized with the skill in full-edit mode, fact-lock respected (same facts, no invented content).
- Run date: 2026-11-28.

## Results

| # | Text | Scanner (skill-internal) | Detector P(machine) |
|---|------|--------------------------|---------------------|
| 1 | raw | 86/100 (1 hard ban, 2 markers) | 0.9997 |
| 1 | humanized | 100/100 | 0.9995 |
| 2 | raw | 98/100 (0 hard bans, 2 markers) | 0.9997 |
| 2 | humanized | 100/100 | 0.9996 |

## How to read this (honestly)

- The **internal scanner** behaves as expected: hard bans and markers removed, cleanliness 86 to 100 and 98 to 100.
- The **external detector does not move**: all four texts are classified as machine with roughly 99.95%+ probability. With 2 texts and a light, fact-locked edit pass, this is the honest outcome: a strong detector reads statistical properties that surface cleanup does not touch, and the official test texts are the benchmark's hard setting (generated or fine-tuned to mimic human style).
- This is consistent with the skill's own thesis: removing marker checklists is not enough — detection is statistical and adversarial, and the skill is a quality tool, not an evasion tool.
- **Limitations**: N=2; PoC detector (single-pass recipe, not the winning system); probabilities are saturated (0.0002 differences are noise). Quantifying any real effect would need the full test set, a deeper rewrite pass, and multiple detectors (e.g., Pangram, an industrial participant in DeSegMa-IT).

## Reproduce

- Data: official DeSegMa-IT SubTask A ([site](https://desegma.github.io/), [overview paper](https://aclanthology.org/2026.evalita-1.5.pdf))
- Scripts in this folder: `train_v2.py` (detector training), `predict.py` (inference on the four texts)
- Requires: Python 3.12, torch, transformers<5 (the UmBERTo tokenizer breaks on 5.x)
