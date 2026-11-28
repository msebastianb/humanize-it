# humanize-it

An agent skill (**Hermes Agent**, Claude Code, Cursor, Codex, anything that reads skills dirs) that **humanizes Italian text**: it strips the signs of AI generation and brings the author's voice back. Italian only.

## What you get

- **52 patterns** across 12 categories: burocratese and nominal style, English calques and translationese, the overused copula «è», pro-drop violations, false friends, information rhythm and density, 2025-2026 fingerprints (ragged meditative sentences, pseudo-Socratic Q&A chains, decorative emoji, pseudo-therapeutic register).
- **15 hard bans**: «non solo... ma anche», «Nel mondo di oggi», «riveste un ruolo cruciale», «È importante notare che», the em-dash, and more.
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
> Nel mondo di oggi l'IA riveste un ruolo cruciale. È importante notare che rappresenta un potente strumento per l'ottimizzazione dei flussi di lavoro.

**After:**
> Nell'ultimo anno ho messo strumenti IA in tre progetti. Due sono andati il doppio più veloci; il terzo è saltato, perché nessuno controllava più quello che scriveva il modello.

## License

MIT. See [LICENSE](LICENSE).
