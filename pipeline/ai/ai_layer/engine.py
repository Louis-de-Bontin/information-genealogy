"""Exa export -> InvestigationPlayback.

Offline judge is the pitch path: no network, same labels every run.
Grok (grok-4.3 extract, grok-4.7 judge) may relabel non-origin nodes when
XAI_API_KEY is set. Contract rules are applied after either judge.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

from ai_layer.claim_relevance import MIN_MENTION_RELEVANCE, claim_score, mention_relevance
from ai_layer.grok_client import (
    GrokUnavailable,
    complete_json,
    extract_model,
    judge_model,
)
from ai_layer.judge_config import resolve_judge
from ai_layer.plan import _is_demo_claim

log = logging.getLogger("ai_layer")

MAX_UNDATED = 5


def _max_nodes() -> int:
    import os

    raw = os.environ.get("AI_MAX_NODES", "24").strip()
    try:
        return max(5, min(40, int(raw)))
    except ValueError:
        return 24


def _max_variant_new_nodes() -> int:
    import os

    raw = os.environ.get("AI_MAX_VARIANT_NEW_NODES", "8").strip()
    try:
        return max(1, min(20, int(raw)))
    except ValueError:
        return 8

_DEBUNK_CUES = (
    "no evidence",
    "there is no",
    "was never",
    "it was never",
    "never a facebook",
    "n'a jamais",
    "n’a jamais",
    "short answer: no",
    "fact-checked",
    "fact checked",
    "is not true",
    "isn't true",
    "not true that",
)

_CITE_CUES = (
    "digiday",
    "littlethings",
    "little things",
    "multiple publishers",
    "according to multiple",
    "two of facebook",
    "and mic",
    "mic and",
    "mic's",
    "mic,",
)

_STANCES = {"repeats_as_fact", "questions_or_debunks", "reports_original", "unclear"}
_INDEPENDENCE = {"independent", "repetition", "unknown"}
_EDGE_TYPES = {"derived-from", "similar-to", "mutated-to", "none"}


@dataclass
class Judgment:
    id: str
    text: str
    stance: str
    cluster_id: str
    independence: str
    is_origin: bool
    published_at: str | None
    source_name: str | None = None
    parent_id: str | None = None
    edge_type: str | None = None
    confidence: float = 0.0
    evidence: str | None = None


@dataclass
class BuildResult:
    graph: dict[str, Any]
    judge: str
    warnings: list[str]


def mention_published_at(mention: dict[str, Any]) -> str | None:
    """Null when the Exa date is missing or suspect. Those nodes stay off the timeline."""
    quality = mention.get("date_quality")
    if quality in {"missing", "suspect_url_year_mismatch"}:
        return None
    published = mention.get("published_date")
    if not published:
        return None
    return str(published)


def _clean(text: str) -> str:
    without_marks = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    without_marks = without_marks.replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", without_marks).strip()


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [part.strip() for part in parts if part.strip()]


_STOPWORDS = {
    "that", "this", "with", "from", "have", "were", "been", "they", "their", "about",
    "while", "which", "would", "could", "should", "there", "these", "those", "into",
    "than", "then", "when", "what", "will", "also", "said", "says", "more", "most",
}


def _sentence_score(sentence: str, title: str | None, claim: str = "") -> int:
    low = sentence.lower()
    score = claim_score(low, claim)
    facebook_demo = _is_demo_claim(claim)
    if facebook_demo:
        if re.search(r"85\s*(%|percent)|eighty-five|85%", low):
            score += 5
        elif re.search(r"\b85\b", low):
            score += 2
        if any(
            phrase in low
            for phrase in (
                "sound off",
                "without sound",
                "without the sound",
                "audio turned off",
                "volume",
                "muted",
                "silent",
            )
        ):
            score += 3
        if any(word in low for word in ("watched", "views", "viewership", "played", "happen", "watch")):
            score += 2
    if any(cue in low for cue in _DEBUNK_CUES):
        score += 6
    if "according to" in low:
        score += 2
    if title and title.lower()[:48] in low:
        score -= 4
    if " by " in low and re.search(r"\b20\d\d\b", low):
        score -= 2
    return score


def _candidate_sentences(mention: dict[str, Any]) -> list[str]:
    """Score lines separately so a repeated title does not bury the figure."""
    chunks: list[str] = []
    for highlight in mention.get("highlights") or []:
        chunks.extend(re.split(r"\n+", str(highlight)))
    if mention.get("snippet"):
        chunks.append(str(mention["snippet"]))
    sentences: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        cleaned = _clean(chunk)
        if len(cleaned) < 12:
            continue
        parts = _sentences(cleaned) or [cleaned]
        for part in parts:
            key = part.lower()
            if key in seen:
                continue
            seen.add(key)
            sentences.append(part)
    return sentences


def extract_quote(mention: dict[str, Any], claim: str = "") -> str:
    """Claim sentence, plus the next sentence when it carries attribution or a rebuttal."""
    title = mention.get("title")
    sentences = _candidate_sentences(mention)
    if not sentences:
        return _clean(str(mention.get("snippet") or title or "")) or "No quoted claim in the passage."

    scores = [_sentence_score(sentence, str(title) if title else None, claim) for sentence in sentences]
    best_i = max(range(len(sentences)), key=lambda index: scores[index])
    if scores[best_i] <= 0:
        best_i = 0
    chosen = sentences[best_i]
    window = [chosen]
    chosen_low = chosen.lower()
    # Keep the attribution sentence when the claim sentence itself does not name a source.
    cite_cues = _CITE_CUES if _is_demo_claim(claim) else ()
    already_marked = any(cue in chosen_low for cue in cite_cues) or any(
        cue in chosen_low for cue in _DEBUNK_CUES
    )
    if not already_marked and best_i + 1 < len(sentences):
        nxt = sentences[best_i + 1]
        low = nxt.lower()
        if any(cue in low for cue in cite_cues) or any(cue in low for cue in _DEBUNK_CUES):
            window.append(nxt)
    return " ".join(window)[:700]


def _passage(mention: dict[str, Any]) -> str:
    highlights = " ".join(str(part) for part in (mention.get("highlights") or []))
    snippet = str(mention.get("snippet") or "")
    title = str(mention.get("title") or "")
    return _clean(" ".join((highlights, snippet, title)))


def _grounded(quote: str, mention: dict[str, Any]) -> bool:
    needle = _clean(quote).lower()
    if len(needle) < 24:
        return False
    return needle in _passage(mention).lower()


def select_mentions(exa_output: dict[str, Any]) -> list[dict[str, Any]]:
    """Drop pages that miss the claim's figure, then keep at most 40.

    One strong page per year is kept before rank fills the rest, so the
    timeline is not only the origin week. Undated and suspect-dated pages
    are capped because the UI parks them in a side list.
    """
    origin_id = (exa_output.get("origin_candidate") or {}).get("mention_id")
    claim = _claim_text(exa_output)
    claim_has_figures = bool(re.findall(r"\d+(?:\.\d+)?", claim))
    variant_mode = bool(exa_output.get("variant_mode"))
    ancestor_claim = str(exa_output.get("ancestor_claim") or "")
    ancestor_figures = set(re.findall(r"\d+(?:\.\d+)?", ancestor_claim))
    kept: list[dict[str, Any]] = []
    for mention in exa_output.get("mentions") or []:
        if not isinstance(mention, dict) or not mention.get("id"):
            continue
        if origin_id and mention.get("id") == origin_id:
            kept.append(mention)
            continue
        if claim_has_figures and not variant_mode:
            if mention.get("claim_figure_match") is False:
                continue
        elif variant_mode and claim_has_figures:
            figures = {str(f) for f in (mention.get("figures") or [])}
            if (
                mention.get("claim_figure_match") is False
                and not (figures & ancestor_figures)
                and mention_relevance(mention, claim) < MIN_MENTION_RELEVANCE
            ):
                continue
        elif mention_relevance(mention, claim) < MIN_MENTION_RELEVANCE:
            continue
        kept.append(mention)

    def score(mention: dict[str, Any]) -> int:
        value = 0
        if origin_id and mention.get("id") == origin_id:
            value += 1000
        if mention.get("names_origin_domain"):
            value += 50
        ranks = [item for item in (mention.get("rank") or {}).values() if isinstance(item, int)]
        if ranks:
            value += max(0, 40 - min(ranks))
        if mention.get("date_quality") == "ok":
            value += 10
        return value

    kept.sort(key=lambda mention: (-score(mention), str(mention.get("id"))))

    chosen: list[dict[str, Any]] = []
    chosen_ids: set[str] = set()

    pinned_existing = 0
    if variant_mode:
        pinned_existing = sum(
            1 for m in kept if "existing" in (m.get("found_by") or [])
        )
    node_cap = _max_nodes()
    if variant_mode:
        node_cap = pinned_existing + _max_variant_new_nodes()

    def add(mention: dict[str, Any]) -> None:
        mention_id = str(mention["id"])
        is_pinned = variant_mode and "existing" in (mention.get("found_by") or [])
        if mention_id in chosen_ids:
            return
        if not is_pinned and len(chosen) >= node_cap:
            return
        undated = mention_published_at(mention) is None
        undated_count = sum(1 for item in chosen if mention_published_at(item) is None)
        if undated and undated_count >= MAX_UNDATED and mention_id != origin_id:
            return
        chosen.append(mention)
        chosen_ids.add(mention_id)

    if variant_mode:
        for mention in kept:
            if "existing" in (mention.get("found_by") or []):
                add(mention)

    for mention in kept:
        if origin_id and mention.get("id") == origin_id:
            add(mention)

    seen_years: set[str] = set()
    for mention in kept:
        published = mention_published_at(mention)
        if not published:
            continue
        year = published[:4]
        if year in seen_years:
            continue
        add(mention)
        seen_years.add(year)

    for mention in kept:
        add(mention)

    chosen.sort(
        key=lambda mention: (
            mention_published_at(mention) is None,
            mention_published_at(mention) or "",
            str(mention.get("id")),
        )
    )
    return chosen


def _is_debunk(text: str) -> bool:
    low = text.lower()
    return any(cue in low for cue in _DEBUNK_CUES)


def _cites_measurement(text: str, *, claim: str = "") -> bool:
    if not _is_demo_claim(claim):
        low = text.lower()
        return "according to" in low and not _is_debunk(text)
    low = text.lower()
    return any(cue in low for cue in _CITE_CUES)


def _scope_mutation(text: str, *, claim: str = "") -> str | None:
    """How a later page widens the figure. None when it still credits the measurement."""
    if not _is_demo_claim(claim):
        return None
    if _cites_measurement(text, claim=claim) or _is_debunk(text):
        return None
    low = text.lower()
    if "new study" in low or "a study reports" in low:
        return "all_facebook" if "facebook" in low else "all_video"
    if "all facebook" in low:
        return "all_facebook"
    if re.search(r"facebook videos?\b", low) and re.search(
        r"\b(watched|played|views?|viewership)\b", low
    ):
        return "all_facebook"
    if (
        "facebook" not in low
        and re.search(r"\bvideos?\b", low)
        and re.search(r"\b(watched|played|views?)\b", low)
    ):
        return "all_video"
    return None


def _short(text: str, limit: int = 160) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def _cluster_for(mutation: str | None, debunk: bool) -> str:
    if debunk:
        return "c_debunk"
    if mutation == "all_video":
        return "c_mutated_all_video"
    if mutation == "all_facebook":
        return "c_mutated_all_facebook"
    return "c_origin"


def judge_offline(
    mentions: list[dict[str, Any]],
    exa_output: dict[str, Any],
) -> list[Judgment]:
    """Deterministic labels. The Digiday -> TechCrunch pair is the pitch check."""
    claim = _claim_text(exa_output)
    origin_candidate = (exa_output.get("origin_candidate") or {}).get("mention_id")
    origin_id = origin_candidate if any(m.get("id") == origin_candidate for m in mentions) else None
    if origin_id is None:
        dated = [m for m in mentions if mention_published_at(m)]
        if dated:
            origin_id = str(dated[0]["id"])
        elif mentions:
            origin_id = str(mentions[0]["id"])

    drafts: list[Judgment] = []
    for mention in mentions:
        text = extract_quote(mention, claim)
        is_origin = mention.get("id") == origin_id
        debunk = _is_debunk(text)
        mutation = None if is_origin else _scope_mutation(text, claim=claim)
        if is_origin:
            stance = "reports_original"
            independence = "independent"
        elif debunk:
            stance = "questions_or_debunks"
            independence = "repetition"
        else:
            stance = "repeats_as_fact"
            independence = "repetition"
        drafts.append(
            Judgment(
                id=str(mention["id"]),
                text=text,
                stance=stance,
                cluster_id=_cluster_for(mutation, debunk and not is_origin),
                independence=independence,
                is_origin=is_origin,
                published_at=mention_published_at(mention),
                source_name=mention.get("domain"),
            )
        )

    by_id = {item.id: item for item in drafts}
    origin = by_id.get(origin_id) if origin_id else None
    for item in drafts:
        if item.is_origin or origin is None:
            item.parent_id = None
            item.edge_type = None
            continue
        item.parent_id = _parent_id(item, drafts, origin, claim)
        parent = by_id.get(item.parent_id or "") if item.parent_id else None
        item.edge_type = _edge_type(item, parent, claim=claim)
        item.confidence = _confidence(item, claim=claim)
        parent = by_id.get(item.parent_id or "")
        item.evidence = _evidence(item, parent)
    return drafts


def _parent_id(item: Judgment, drafts: list[Judgment], origin: Judgment | None, claim: str) -> str | None:
    """Pick the earliest plausible earlier page, not always the origin."""
    if origin is None:
        return None
    if _is_demo_claim(claim) and item.cluster_id in {"c_mutated_all_facebook", "c_mutated_all_video"}:
        earlier = [
            other
            for other in drafts
            if other.cluster_id == item.cluster_id
            and other.id != item.id
            and not other.is_origin
            and other.published_at
            and item.published_at
            and other.published_at < item.published_at
        ]
        if earlier:
            earlier.sort(key=lambda other: other.published_at or "")
            return earlier[0].id
        undated_echo = [
            other
            for other in drafts
            if other.cluster_id == item.cluster_id
            and other.id != item.id
            and not other.is_origin
            and other.published_at
            and item.published_at is None
        ]
        if undated_echo:
            undated_echo.sort(key=lambda other: other.published_at or "")
            return undated_echo[0].id
        return origin.id
    if _is_demo_claim(claim):
        return origin.id
    dated_earlier = [
        other
        for other in drafts
        if other.id != item.id
        and other.published_at
        and item.published_at
        and other.published_at < item.published_at
    ]
    if dated_earlier:
        dated_earlier.sort(
            key=lambda other: (claim_score(other.text.lower(), claim), other.published_at or ""),
            reverse=True,
        )
        return dated_earlier[0].id
    return origin.id


def _edge_type(item: Judgment, parent: Judgment | None, *, claim: str = "") -> str:
    if parent is None:
        return "similar-to"
    both_dated = bool(item.published_at and parent.published_at)
    if not both_dated:
        return "similar-to"
    if item.cluster_id == "c_debunk" or _cites_measurement(item.text, claim=claim):
        return "derived-from"
    if _is_demo_claim(claim) and item.cluster_id in {"c_mutated_all_facebook", "c_mutated_all_video"} and parent.is_origin:
        return "mutated-to"
    if _is_demo_claim(claim) and item.cluster_id in {"c_mutated_all_facebook", "c_mutated_all_video"}:
        return "derived-from"
    if claim_score(item.text.lower(), claim) >= MIN_MENTION_RELEVANCE + 1:
        return "derived-from"
    return "similar-to"


def _confidence(item: Judgment, *, claim: str = "") -> float:
    if item.edge_type == "similar-to":
        return 0.5
    if item.edge_type == "mutated-to":
        return 0.62
    if _cites_measurement(item.text, claim=claim) or item.cluster_id == "c_debunk":
        return 0.9
    return 0.75


def _evidence(item: Judgment, parent: Judgment | None) -> str:
    quote = _short(item.text, 140)
    name = parent.source_name if parent and parent.source_name else "the earlier page"
    if item.edge_type == "mutated-to":
        return f"Wording and date differ from {name}. {quote}"
    if item.edge_type == "similar-to":
        return f"Related wording. Date order is not established. {quote}"
    return f"Restates {name}. {quote}"


def _mention_by_id(mentions: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(mention["id"]): mention for mention in mentions}


_VARIANT_ADD_JUDGE_SYSTEM = """Label only the new pages for a claim variant extension. Use only the quote text provided.

anchor_parent_id is the default earlier parent for every new page. Do not mark any node as the origin.
parent_id must be anchor_parent_id unless the quote clearly cites a different earlier page in this list."""


def judge_variant_additions_grok(
    mentions: list[dict[str, Any]],
    *,
    claim: str,
    parent_id: str | None,
    offline: list[Judgment],
    timeout_s: float = 12.0,
    batch_size: int = 4,
    passage_chars: int = 400,
) -> list[Judgment]:
    """Single-pass (batched) Grok judge for new variant pages. Skips quote extraction."""
    offline_by_id = {item.id: item for item in offline}
    batches = [mentions[i : i + batch_size] for i in range(0, len(mentions), batch_size)]
    per_batch = max(4.0, min(timeout_s, timeout_s / max(1, len(batches))))
    merged: dict[str, Judgment] = dict(offline_by_id)

    for batch in batches:
        payload_nodes = []
        for mention in batch:
            mention_id = str(mention["id"])
            base = offline_by_id[mention_id]
            payload_nodes.append(
                {
                    "id": mention_id,
                    "published_at": mention_published_at(mention),
                    "text": (base.text or "")[:passage_chars],
                }
            )
        payload = {
            "claim": claim,
            "anchor_parent_id": parent_id,
            "nodes": payload_nodes,
        }
        body = json_dumps(payload)
        log.info(
            "variant judge batch payload_bytes=%s nodes=%s",
            len(body.encode("utf-8")),
            len(payload_nodes),
        )
        raw = complete_json(
            model=judge_model(),
            system=_VARIANT_ADD_JUDGE_SYSTEM,
            user=body,
            schema_name="variant_judge_batch",
            schema=_JUDGE_SCHEMA,
            max_completion_tokens=min(900, 180 * len(payload_nodes)),
            timeout_s=per_batch,
        )
        quotes = {str(m["id"]): offline_by_id[str(m["id"])].text for m in batch}
        for item in _parse_grok_nodes(raw, batch, offline_by_id, quotes):
            merged[item.id] = item
    return list(merged.values())


def judge_with_grok(
    mentions: list[dict[str, Any]],
    exa_output: dict[str, Any],
    offline: list[Judgment],
) -> list[Judgment]:
    """Ask Grok to label every non-origin node. Raises GrokUnavailable on failure."""
    offline_by_id = {item.id: item for item in offline}
    origin = next(item for item in offline if item.is_origin) if any(i.is_origin for i in offline) else None
    extracted = _grok_quotes(mentions, offline_by_id)
    payload = {
        "claim": _claim_text(exa_output),
        "origin": None
        if origin is None
        else {
            "id": origin.id,
            "published_at": origin.published_at,
            "text": origin.text,
        },
        "nodes": [
            {
                "id": str(mention["id"]),
                "domain": mention.get("domain"),
                "published_at": mention_published_at(mention),
                "names_origin_domain": bool(mention.get("names_origin_domain")),
                "text": extracted.get(str(mention["id"])) or offline_by_id[str(mention["id"])].text,
            }
            for mention in mentions
        ],
    }
    raw = complete_json(
        model=judge_model(),
        system=_JUDGE_SYSTEM,
        user=json_dumps(payload),
        schema_name="genealogy_judgments",
        schema=_JUDGE_SCHEMA,
        max_completion_tokens=4096,
    )
    return _parse_grok_nodes(raw, mentions, offline_by_id, extracted)


def _grok_quotes(
    mentions: list[dict[str, Any]],
    offline_by_id: dict[str, Judgment],
) -> dict[str, str]:
    """grok-4.3 copies the claim sentence. Ungrounded quotes are discarded."""
    packets = []
    for mention in mentions:
        passage = _passage(mention)[:600]
        packets.append(
            {
                "id": str(mention["id"]),
                "title": mention.get("title"),
                "passage": passage,
            }
        )
    try:
        raw = complete_json(
            model=extract_model(),
            system=(
                "Copy the one sentence that states or rejects the claim. "
                "The sentence must appear verbatim in the passage. Do not paraphrase. "
                "If the page rejects the claim, copy the rejection sentence."
            ),
            user=json_dumps({"passages": packets}),
            schema_name="claim_quotes",
            schema=_QUOTE_SCHEMA,
            max_completion_tokens=2048,
        )
    except GrokUnavailable:
        log.warning("Quote extraction fell back to the offline quote picker.")
        return {}

    quotes: dict[str, str] = {}
    by_id = _mention_by_id(mentions)
    for item in raw.get("quotes") or []:
        if not isinstance(item, dict):
            continue
        mention_id = str(item.get("id") or "")
        text = str(item.get("text") or "").strip()
        mention = by_id.get(mention_id)
        if mention is None or mention_id not in offline_by_id:
            continue
        if text and _grounded(text, mention):
            quotes[mention_id] = text
    return quotes


def _parse_grok_nodes(
    raw: dict[str, Any],
    mentions: list[dict[str, Any]],
    offline_by_id: dict[str, Judgment],
    quotes: dict[str, str],
) -> list[Judgment]:
    parsed: list[Judgment] = []
    by_id = _mention_by_id(mentions)
    for item in raw.get("nodes") or []:
        if not isinstance(item, dict):
            continue
        mention_id = str(item.get("id") or "")
        base = offline_by_id.get(mention_id)
        mention = by_id.get(mention_id)
        if base is None or mention is None:
            continue
        text = quotes.get(mention_id) or base.text
        stance = item.get("stance")
        independence = item.get("independence")
        edge_type = item.get("edge_type")
        cluster_id = str(item.get("cluster_id") or base.cluster_id)
        parent_id = item.get("parent_id")
        try:
            confidence = float(item.get("confidence") if item.get("confidence") is not None else base.confidence)
        except (TypeError, ValueError):
            confidence = base.confidence
        parsed.append(
            Judgment(
                id=mention_id,
                text=text,
                stance=stance if stance in _STANCES else base.stance,
                cluster_id=cluster_id if cluster_id.startswith("c_") else base.cluster_id,
                independence=independence if independence in _INDEPENDENCE else base.independence,
                is_origin=False,
                published_at=base.published_at,
                source_name=base.source_name,
                parent_id=str(parent_id) if parent_id else None,
                edge_type=edge_type if edge_type in _EDGE_TYPES else None,
                confidence=min(1.0, max(0.0, confidence)),
                evidence=_short(str(item.get("evidence") or ""), 220) or None,
            )
        )
    return parsed


def _grok_origin_candidate(
    grok: list[Judgment] | None,
    mentions: list[dict[str, Any]],
    claim: str,
) -> str | None:
    if not grok:
        return None
    by_id = _mention_by_id(mentions)
    best_id: str | None = None
    best_date: str | None = None
    for item in grok:
        if item.stance != "reports_original":
            continue
        mention = by_id.get(item.id)
        if mention is None or mention_relevance(mention, claim) < MIN_MENTION_RELEVANCE:
            continue
        published = mention_published_at(mention)
        if not published:
            continue
        if best_date is None or published < best_date:
            best_id = item.id
            best_date = published
    return best_id


def reconcile(
    offline: list[Judgment],
    grok: list[Judgment] | None,
    *,
    claim: str = "",
    mentions: list[dict[str, Any]] | None = None,
) -> list[Judgment]:
    """Merge Grok labels. Grok may move origin to the earliest relevant dated page."""
    if not grok:
        return offline
    grok_by_id = {item.id: item for item in grok}
    known = {item.id: item for item in offline}
    merged: list[Judgment] = []
    for base in offline:
        if base.is_origin:
            merged.append(base)
            continue
        proposal = grok_by_id.get(base.id)
        if proposal is None or not _proposal_ok(proposal, base, known, claim=claim):
            merged.append(base)
            continue
        proposal.is_origin = False
        proposal.published_at = base.published_at
        if not proposal.evidence:
            proposal.evidence = base.evidence
        merged.append(proposal)

    new_origin = _grok_origin_candidate(grok, mentions or [], claim)
    if new_origin:
        for item in merged:
            item.is_origin = item.id == new_origin
            if item.is_origin:
                item.parent_id = None
                item.edge_type = None
                item.stance = "reports_original"
                item.independence = "independent"
                item.cluster_id = "c_origin"
    return _apply_contract_rules(merged, claim=claim)


def _proposal_ok(proposal: Judgment, base: Judgment, known: dict[str, Judgment], *, claim: str = "") -> bool:
    if proposal.edge_type in {None, "none"}:
        return False
    if proposal.parent_id is None or proposal.parent_id == proposal.id:
        return False
    parent = known.get(proposal.parent_id)
    if parent is None:
        return False
    if proposal.published_at and parent.published_at and parent.published_at > proposal.published_at:
        return False
    if _cites_measurement(proposal.text, claim=claim) and proposal.edge_type == "mutated-to" and not _is_debunk(proposal.text):
        return False
    return True


def _apply_contract_rules(items: list[Judgment], *, claim: str = "") -> list[Judgment]:
    """Citation, date order, and diff rules that neither judge is allowed to break."""
    by_id = {item.id: item for item in items}
    for item in items:
        if item.is_origin:
            item.parent_id = None
            item.edge_type = None
            item.stance = "reports_original"
            item.independence = "independent"
            item.cluster_id = "c_origin"
            continue
        parent = by_id.get(item.parent_id or "")
        previous_type = item.edge_type
        if parent is None or parent.id == item.id:
            item.parent_id = None
            item.edge_type = "similar-to"
            parent = None
        elif item.published_at and parent.published_at and parent.published_at > item.published_at:
            item.parent_id = None
            item.edge_type = "similar-to"
            parent = None
        elif not item.published_at or not parent.published_at:
            item.edge_type = "similar-to"
        elif _is_debunk(item.text) or _cites_measurement(item.text, claim=claim):
            if item.edge_type == "mutated-to":
                item.edge_type = "derived-from"
        elif item.edge_type not in {"derived-from", "similar-to", "mutated-to"}:
            item.edge_type = "similar-to"
        if item.edge_type == "similar-to":
            item.confidence = min(item.confidence or 0.5, 0.5)
        item.confidence = round(min(1.0, max(0.0, item.confidence or 0.5)), 2)
        if not item.evidence or item.edge_type != previous_type:
            item.evidence = _evidence(item, parent)
    return items


def _claim_text(exa_output: dict[str, Any]) -> str:
    payload = exa_output.get("input") or {}
    claim = payload.get("claim_text") or payload.get("raw") or ""
    claim = str(claim).strip()
    return claim or "claim"


def json_dumps(payload: dict[str, Any]) -> str:
    import json

    return json.dumps(payload, ensure_ascii=False)


_QUOTE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["quotes"],
    "properties": {
        "quotes": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "text"],
                "properties": {
                    "id": {"type": "string"},
                    "text": {"type": "string"},
                },
            },
        }
    },
}

_JUDGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["nodes"],
    "properties": {
        "nodes": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "id",
                    "stance",
                    "cluster_id",
                    "independence",
                    "parent_id",
                    "edge_type",
                    "confidence",
                    "evidence",
                ],
                "properties": {
                    "id": {"type": "string"},
                    "stance": {
                        "type": "string",
                        "enum": [
                            "repeats_as_fact",
                            "questions_or_debunks",
                            "reports_original",
                            "unclear",
                        ],
                    },
                    "cluster_id": {"type": "string"},
                    "independence": {
                        "type": "string",
                        "enum": ["independent", "repetition", "unknown"],
                    },
                    "parent_id": {"type": ["string", "null"]},
                    "edge_type": {
                        "type": "string",
                        "enum": ["derived-from", "similar-to", "mutated-to", "none"],
                    },
                    "confidence": {"type": "number"},
                    "evidence": {"type": ["string", "null"]},
                },
            },
        }
    },
}

_JUDGE_SYSTEM = """You label a provenance graph for one claim. Use only the quotes in the user message. Do not browse and do not invent wording.

The origin is already chosen. Leave the origin node's parent_id null and its edge_type "none". Do not mark another node as the origin.

For every other node pick one earlier parent_id and one edge_type:
- derived-from: the page restates the parent or names it as the source.
- mutated-to: the page changes the scope or the attribution of the number. A publisher's own figure becomes platform-wide, a source becomes "a study", or the platform qualifier disappears.
- similar-to: related wording, but lineage is not established, or the page has no usable date.
- none: the page is not about this claim.

A page that names an earlier outlet, study or person as the source of the claim is derived-from, not mutated-to, unless it is rejecting the claim.
stance is how the page treats the claim. cluster_id is c_origin, c_debunk, c_mutated_<short_scope> for a changed version, or another c_ snake_case id.
independence is independent only when the page brings its own measurement. Otherwise repetition.
parent_id must be an earlier node. confidence is between 0 and 1. evidence is one short sentence for an edge tooltip."""


def build_graph_result(
    exa_output: dict[str, Any],
    *,
    judge: str | None = None,
) -> BuildResult:
    requested = resolve_judge(judge)
    warnings: list[str] = []
    claim = _claim_text(exa_output)
    variant_mode = bool(exa_output.get("variant_mode"))

    selected = select_mentions(exa_output)
    offline = judge_offline(selected, exa_output)
    used = "offline"
    judgments = offline
    if requested == "grok":
        try:
            grok_nodes = judge_with_grok(selected, exa_output, offline)
            judgments = reconcile(offline, grok_nodes, claim=claim, mentions=selected)
            used = "grok"
        except GrokUnavailable as exc:
            warnings.append(str(exc))
            log.warning("%s", exc)
        except Exception as exc:  # noqa: BLE001 — demo must not crash if the API misbehaves
            message = f"Grok judge failed ({exc.__class__.__name__}). Used the offline judge."
            warnings.append(message)
            log.warning("%s", message)

    # Offline judgments already satisfy the rules; reconcile() runs them again
    # only when Grok returned something. Re-apply so a hand-edited list is safe.
    if used == "offline":
        judgments = _apply_contract_rules(judgments, claim=claim)

    from ai_layer.playback import to_playback

    playback = to_playback(exa_output, selected, judgments)
    if used == "grok" and playback.get("conclusion"):
        try:
            _conclude_with_grok(exa_output, playback)
        except GrokUnavailable as exc:
            warnings.append(f"Grok conclusion failed; kept the rule-based summary. {exc}")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"Grok conclusion failed ({exc.__class__.__name__}); kept the rule-based summary.")
    if variant_mode:
        from ai_layer.variant_merge import apply_variant_conclusion

        focal = str(exa_output.get("focal_claim") or exa_output.get("ancestor_claim") or claim)
        variant = str(exa_output.get("variant_claim") or claim)
        apply_variant_conclusion(playback, focal_claim=focal, variant_claim=variant)
    return BuildResult(graph=playback, judge=used, warnings=warnings)


_CONCLUSION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["assessment", "summary", "unresolved"],
    "properties": {
        "assessment": {"type": "string", "enum": ["supported", "contradicted", "mixed", "unresolved"]},
        "summary": {"type": "string"},
        "unresolved": {"type": "array", "items": {"type": "string"}},
    },
}

_CONCLUSION_SYSTEM = """You write the finding for a claim-provenance investigation. Use only the source quotes given.
assessment: supported when the sources back the claim as stated, contradicted when they reject it, mixed when later versions changed or overstated it, unresolved when the sources cannot settle it.
summary: two plain sentences at most. Say where the claim first appeared among these sources and how it changed. Name outlets, not node ids.
unresolved: up to three short open questions. Empty when nothing is open."""


def _conclude_with_grok(exa_output: dict[str, Any], playback: dict[str, Any]) -> None:
    """Replace the rule-based conclusion text with Grok's reading of the quotes."""
    nodes = sorted(
        playback.get("nodes") or [],
        key=lambda node: (node.get("at") is None, node.get("at") or 0),
    )
    payload = {
        "claim": _claim_text(exa_output),
        "sources": [
            {
                "publisher": node.get("publisher"),
                "published_ms": node.get("at"),
                "role": node.get("role"),
                "quote": _short(str(node.get("excerpt") or ""), 400),
            }
            for node in nodes[:_max_nodes()]
        ],
    }
    raw = complete_json(
        model=judge_model(),
        system=_CONCLUSION_SYSTEM,
        user=json_dumps(payload),
        schema_name="genealogy_conclusion",
        schema=_CONCLUSION_SCHEMA,
        max_completion_tokens=1024,
    )
    conclusion = playback["conclusion"]
    summary = str(raw.get("summary") or "").strip()
    if summary:
        conclusion["summary"] = summary
    if raw.get("assessment") in {"supported", "contradicted", "mixed", "unresolved"}:
        conclusion["assessment"] = raw["assessment"]
    unresolved = [str(item).strip() for item in raw.get("unresolved") or [] if str(item).strip()]
    conclusion["unresolved"] = unresolved[:3]


def build_graph(exa_output: dict[str, Any], *, judge: str | None = None) -> dict[str, Any]:
    """Map an exa_layer_contract export to an InvestigationPlayback dict."""
    return build_graph_result(exa_output, judge=judge).graph
