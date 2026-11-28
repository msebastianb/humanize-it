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
> Nel mondo di oggi l'intelligenza artificiale gioca un ruolo cruciale. È importante notare che rappresenta un potente strumento per l'ottimizzazione dei flussi di lavoro — non solo riduce i tempi, ma anche gli errori. In conclusione, le aziende che la adottano ottengono un vantaggio competitivo.

**After:**
> L'IA conta, ormai. Snellisce i flussi di lavoro: i tempi si accorciano, gli errori calano. Le aziende che la adottano, il vantaggio se lo prendono.

*Scanner: 6 hard bans, CLEANLINESS 33/100 → 0 hard bans, 100/100. Same facts, different voice.*

## License

MIT. See [LICENSE](LICENSE).
