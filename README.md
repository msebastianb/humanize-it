# humanize-it

An agent skill (**Hermes Agent**, Claude Code, Cursor, Codex, anything that reads skills dirs) that **humanizes Italian text**: it strips the signs of AI generation and brings the author's voice back. Italian only.

## What you get

- **52 patterns** across 12 categories: burocratese and nominal style, English calques and translationese, the overused copula «è», pro-drop violations, false friends, information rhythm and density, 2025-2026 fingerprints (ragged meditative sentences, pseudo-Socratic Q&A chains, decorative emoji, pseudo-therapeutic register).
- **15 hard bans**: «non solo... ma anche», «Nel mondo di oggi», «gioca un ruolo cruciale», «È importante notare che», the em-dash, and more.
- **Living-Italian layer**: intercalari, ci/ne clitics, left dislocation, litote and antifrasi irony.
- **3 modes**: full rewrite, audit (diagnosis only), targeted fix.
- **Fact-lock**: source facts are never altered; no invented details.

## Deterministic scanner included

`skills/humanize-it/scripts/scan.py` counts what an LLM cannot eyeball: hard bans, marker categories, sentence rhythm (burstiness) and Italian morphosyntax (nominalizations, pro-drop, clitics). Zero dependencies: plain Python stdlib.

```bash
python3 skills/humanize-it/scripts/scan.py text.txt
python3 skills/humanize-it/scripts/scan.py text.txt --json
python3 skills/humanize-it/scripts/scan.py - <<'EOF'
Il testo italiano da controllare...
EOF
```

Compare two versions of the same text, axis by axis: `python3 skills/humanize-it/scripts/compare.py a.txt b.txt`.

It prints a `CLEANLINESS: N/100` score (85+ clean, 60-84 targeted edit, below 60 rewrite). The exit code is non-zero when hard bans are found: handy for pre-commit or CI.

## Install

```bash
# Hermes Agent
cp -R skills/humanize-it ~/.hermes/skills/

# Claude Code
cp -R skills/humanize-it ~/.claude/skills/
```

## Layout

```
skills/humanize-it/
├── SKILL.md
└── scripts/
    ├── scan.py
    └── humanize_metrics/
```

## Quick example

**Before:**
> L'intelligenza artificiale sta trasformando il mondo del lavoro. Grazie alla capacità di analizzare grandi quantità di dati, questa tecnologia può supportare le organizzazioni nell'ottimizzazione dei processi e nel miglioramento dell'efficienza. Secondo diversi esperti, la sua adozione non solo contribuisce alla crescita della produttività, ma anche allo sviluppo di nuove competenze. In un panorama in continua evoluzione, la formazione gioca un ruolo fondamentale per coglierne le opportunità.

**After:**
> L'IA cambia il lavoro. Legge montagne di dati e aiuta le aziende a snellire i processi e a guadagnare in efficienza. A quanto pare porta anche più produttività e competenze nuove. E in un mondo che corre, il pezzo che conta è la formazione: le occasioni non si prendono da sole.

*Scanner: 2 hard bans, CLEANLINESS 51/100 → 0 bans, 100/100. Same facts, different voice.*

## Evaluation

A small PoC evaluation against the official DeSegMa-IT benchmark data is in [eval/RESULTS.md](eval/RESULTS.md): a detector trained on the official training set, two official test texts humanized, honest null result.

## License

MIT. See [LICENSE](LICENSE).
