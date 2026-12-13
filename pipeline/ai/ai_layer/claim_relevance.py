"""Term overlap between a traced claim and page text."""

from __future__ import annotations

import re
from typing import Any

MIN_MENTION_RELEVANCE = 2
MIN_ORIGIN_RELEVANCE = 2

_STOPWORDS = {
    "that", "this", "with", "from", "have", "were", "been", "they", "their", "about",
    "while", "which", "would", "could", "should", "there", "these", "those", "into",
    "than", "then", "when", "what", "will", "also", "said", "says", "more", "most",
}


def _claim_terms(claim: str) -> set[str]:
    words = re.findall(r"[a-z0-9']+", claim.lower())
    return {word for word in words if len(word) > 3 and word not in _STOPWORDS}


def claim_score(low: str, claim: str) -> int:
    if not claim:
        return 0
    score = 0
    for figure in set(re.findall(r"\d+(?:\.\d+)?", claim)):
        if re.search(rf"(?<![\d.]){re.escape(figure)}(?![\d])", low):
            score += 3
    terms = _claim_terms(claim)
    if terms:
        score += min(4, sum(1 for term in terms if term in low))
    return score


def mention_relevance(mention: dict[str, Any], claim: str) -> int:
    parts = [str(part) for part in (mention.get("highlights") or [])]
    if mention.get("snippet"):
        parts.append(str(mention["snippet"]))
    if mention.get("title"):
        parts.append(str(mention["title"]))
    return claim_score(" ".join(parts).lower(), claim)