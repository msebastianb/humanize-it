"""Document-level structural metrics: paragraph burstiness and the "listicle" signature.

Complements burstiness.py (which covers SENTENCE rhythm) with what detectors
assess at DOCUMENT LEVEL: paragraphs all of the same length and repetitive
lists give away template-style generation, even when every single sentence
has been cleaned.

These signals hit multi-section / listicle text (posts, guides). On single-block
prose they stay inert (few paragraphs, no lists) and carry no score penalty,
so they do not affect corpus calibration.
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass

from .segmentation import sentenize

# List-item line: "- * •" marker or "1. / 1)" at the start of a line.
_LIST_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+\S")


@dataclass
class StructureStats:
    paragraphs: int          # number of non-empty paragraphs (separator = blank line)
    para_mean_sent: float    # mean paragraph length in sentences
    para_cv: float           # coefficient of variation of lengths (paragraph burstiness)
    list_items: int          # list-item lines
    listicle_share: float    # share of list-item lines among non-empty lines

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def structure_stats(text: str) -> StructureStats:
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    sent_lens = [len(sentenize(p)) for p in paras]
    sent_lens = [n for n in sent_lens if n > 0]
    n = len(sent_lens)

    mean = statistics.mean(sent_lens) if sent_lens else 0.0
    stdev = statistics.pstdev(sent_lens) if n > 1 else 0.0
    cv = (stdev / mean) if mean else 0.0

    lines = [ln for ln in text.splitlines() if ln.strip()]
    list_items = sum(1 for ln in lines if _LIST_RE.match(ln))
    share = (list_items / len(lines)) if lines else 0.0

    return StructureStats(
        paragraphs=n,
        para_mean_sent=round(mean, 1),
        para_cv=round(cv, 3),
        list_items=list_items,
        listicle_share=round(share, 3),
    )


# Thresholds (heuristic, consistent with burstiness.py logic for sentences).
# They fire only on long/structured enough text, to avoid penalizing short
# one-or-two-paragraph prose.
PARA_CV_AI = 0.35          # below = paragraphs too uniform in length
PARA_MIN_COUNT = 6         # on few short paragraphs the cv is unreliable (small
                           # sample): judge paragraph rhythm only on long text
LISTICLE_SHARE_AI = 0.30   # share of list-item lines above this = "listicle" text
LISTICLE_MIN_ITEMS = 6     # and no fewer than this many items (template threshold)


def structure_verdict(s: StructureStats) -> str:
    parts = []
    if s.paragraphs >= PARA_MIN_COUNT and s.para_cv < PARA_CV_AI:
        parts.append(f"⚠ uniform paragraphs (CV={s.para_cv}, target ≥{PARA_CV_AI})")
    else:
        parts.append(f"✓ paragraphs: {s.paragraphs}, CV={s.para_cv}")
    if s.list_items >= LISTICLE_MIN_ITEMS and s.listicle_share > LISTICLE_SHARE_AI:
        parts.append(f"⚠ listicle ({s.list_items} items, {int(s.listicle_share*100)}% of lines)")
    elif s.list_items:
        parts.append(f"list items: {s.list_items}")
    return "; ".join(parts)
