"""Canonical claim text for matching reworded claims."""

from __future__ import annotations

import re

_STOPWORDS = frozenset(
    {
        "that", "this", "with", "from", "have", "were", "been", "they", "their", "about",
        "while", "which", "would", "could", "should", "there", "these", "those", "into",
        "than", "then", "when", "what", "will", "also", "said", "says", "more", "most",
        "only", "just", "very", "such", "other",
    }
)


def canonicalize_claim(claim: str) -> str:
    text = claim.strip().lower()
    text = text.replace("%", " percent ")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    tokens = [t for t in text.split() if len(t) > 2 and t not in _STOPWORDS]
    tokens.sort()
    return " ".join(tokens) if tokens else text


def claim_tokens(claim: str) -> set[str]:
    return set(canonicalize_claim(claim).split())


def token_overlap_score(a: str, b: str) -> float:
    ta, tb = claim_tokens(a), claim_tokens(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    return inter / max(len(ta), len(tb))