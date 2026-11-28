"""Italian morphosyntax: nominalizations, pro-drop, ci/ne clitics.

Replaces the RU "noun/verb ratio" metric (pymorphy3) with the markers that
CORPUS-MARKERS-IT §2.E lists as Italian-specific and detectable without a
POS tagger, with pure regexes (zero dependencies):

1. Nominal style / burocratese: density of deverbal nominalizations
   (-zione, -mento, -ità, -aggio, -anza/-enza). AI-Italian overuses abstract
   nouns where a native speaker would use a verb (Treccani: "stile nominale").
2. Pro-drop: Italian is a null-subject language. AI inserts redundant
   subject pronouns (io/tu/lui/lei/noi/voi/loro), a calque of obligatory
   English subjects. High density = suspicious.
3. ci/ne clitics: AI UNDER-uses them (`vale la pena` instead of `ne vale la pena`).
   Low count on long text = signal (informative verdict, not punitive:
   absence is ambiguous).

NB: thresholds still to be calibrated on the Italian A/B corpus
(DeSegMa/Profiling-UD). Until measured, they are declared heuristics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Italian word: letters (with accents) and an optional internal apostrophe (l'IA).
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ]+(?:['’][A-Za-zÀ-ÿ]+)?")

# Deverbal nominalization suffixes (nominal style). Kept sorted by
# decreasing length for root matching.
_NOMINAL_SUFFIXES = ("zione", "zioni", "mento", "menti", "aggio", "anza", "enza", "ità")

# Tonic subject pronouns. `io/tu/noi/voi` are unambiguous; `lui/lei/loro/egli/
# ella/esso/essa` too as subjects. NB: `lei` is also a courtesy allocutive,
# `loro` also possessive — heuristics, not parsing.
_SUBJECT_PRONOUNS = {"io", "tu", "lui", "lei", "noi", "voi", "loro", "egli", "ella", "esso", "essa"}

# Tell-tale clitics of "living" Italian (ci/ne). Counted as whole words.
_CLITICS = {"ci", "ne", "ce"}


@dataclass
class MorphStats:
    words: int
    nominalizations: int       # deverbal nouns (potential burocratese)
    nominal_ratio: float       # nominalizations / words
    subject_pronouns: int      # redundant tonic subject pronouns (pro-drop)
    pronoun_per_100w: float    # subject-pronoun density per 100 words
    clitics_ci_ne: int         # ci/ne/ce occurrences (under-use = tell)

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def _words(text: str) -> list[str]:
    return [m.group(0).lower() for m in _WORD_RE.finditer(text)]


def morph_stats(text: str) -> MorphStats:
    words = _words(text)
    total = len(words)
    nominal = sum(1 for w in words if len(w) >= 6 and w.endswith(_NOMINAL_SUFFIXES))
    subj = sum(1 for w in words if w in _SUBJECT_PRONOUNS)
    clit = sum(1 for w in words if w in _CLITICS)

    nominal_ratio = (nominal / total) if total else 0.0
    pron_100 = (subj / total * 100) if total else 0.0

    return MorphStats(
        words=total,
        nominalizations=nominal,
        nominal_ratio=round(nominal_ratio, 3),
        subject_pronouns=subj,
        pronoun_per_100w=round(pron_100, 2),
        clitics_ci_ne=clit,
    )


# Heuristic thresholds (to be recalibrated on the corpus, see docstring).
NOMINAL_RATIO_TARGET = 0.07     # >7% nominalizations = suspicious nominal style
PRONOUN_100_TARGET = 2.5        # >2.5 subject pronouns / 100 words = pro-drop violated
CLITIC_MIN_PER_300W = 1         # below this on long text = clitic under-use


def morph_verdict(s: MorphStats) -> str:
    parts: list[str] = []

    if s.nominal_ratio > NOMINAL_RATIO_TARGET:
        parts.append(
            f"⚠ nominal style ({int(s.nominal_ratio*100)}% nominalizations, "
            f"target ≤{int(NOMINAL_RATIO_TARGET*100)}%; {s.nominalizations} cases)"
        )
    else:
        parts.append(f"✓ nominalizations {int(s.nominal_ratio*100)}% (≤{int(NOMINAL_RATIO_TARGET*100)}%)")

    if s.pronoun_per_100w > PRONOUN_100_TARGET:
        parts.append(
            f"⚠ redundant subject pronouns ({s.pronoun_per_100w}/100 words, "
            f"target ≤{PRONOUN_100_TARGET}; pro-drop violated)"
        )
    else:
        parts.append(f"✓ pro-drop ok ({s.pronoun_per_100w} pron./100 words)")

    # Clitic under-use: informative only on long-enough text.
    if s.words >= 300 and s.clitics_ci_ne < CLITIC_MIN_PER_300W * (s.words // 300):
        parts.append(f"⚠ clitics ci/ne under-used ({s.clitics_ci_ne}) — «dry» text")

    return "; ".join(parts)
