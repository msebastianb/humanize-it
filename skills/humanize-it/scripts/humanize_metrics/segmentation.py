"""Dependency-free sentence/word segmentation.

For rhythm metrics (sentence length, burstiness) tokenization is fairly
language-independent: it is enough to split on strong punctuation.
No models, no install — runs on plain Python stdlib, so the scanner
works anywhere.
"""

from __future__ import annotations

import re

# Sentence boundary: strong punctuation followed by a space (or end of text).
# No fine-grained abbreviation handling (sig., etc.): for length dispersion
# the residual noise is negligible.
_SENT_SPLIT = re.compile(r"(?<=[.!?…])[\s ]+")

# Word: letters (with accents) or digits, with an internal apostrophe (l'IA, dell').
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9]+(?:['’][A-Za-zÀ-ÿ0-9]+)?")


def sentenize(text: str) -> list[str]:
    """List of non-empty sentences."""
    return [s for s in (part.strip() for part in _SENT_SPLIT.split(text)) if s]


def word_count(text: str) -> int:
    """Number of word tokens in a fragment."""
    return len(_WORD_RE.findall(text))
