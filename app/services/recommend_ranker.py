"""Pure recall-merge, ranking, diversity and A/B helpers for recommendations.

Everything in this module is deterministic and side-effect free so the
personalized pipeline can be unit-tested without a database.
"""

from __future__ import annotations

import hashlib
import math
from datetime import UTC, datetime
from typing import Any

CHANNEL_WEAK = "weak_knowledge"
CHANNEL_HOT = "hot"
CHANNEL_SAME_CHAPTER = "same_chapter"
CHANNEL_SIMILAR = "similar"
CHANNEL_PERSONAL = "personal"
CHANNEL_MANUAL = "manual"

CHANNEL_LABELS = {
    CHANNEL_WEAK: "薄弱知识点",
    CHANNEL_HOT: "热门资料",
    CHANNEL_SAME_CHAPTER: "同章节",
    CHANNEL_SIMILAR: "相似知识点",
    CHANNEL_PERSONAL: "个人知识库",
    CHANNEL_MANUAL: "手动反馈",
}

# Higher priority wins when the same material is recalled by several channels.
CHANNEL_PRIORITY = {
    CHANNEL_WEAK: 5,
    CHANNEL_PERSONAL: 4,
    CHANNEL_SIMILAR: 3,
    CHANNEL_SAME_CHAPTER: 2,
    CHANNEL_HOT: 1,
}

CHANNEL_WEIGHTS = {
    CHANNEL_WEAK: 45.0,
    CHANNEL_SIMILAR: 34.0,
    CHANNEL_PERSONAL: 30.0,
    CHANNEL_SAME_CHAPTER: 26.0,
    CHANNEL_HOT: 20.0,
}

VARIANT_CONTROL = "A"
VARIANT_TREATMENT = "B"

POPULARITY_WEIGHT = 10.0
FRESHNESS_WEIGHT = 8.0
FRESHNESS_DAYS = 30.0
MULTI_CHANNEL_BONUS = 4.0
MAX_PER_COURSE = 2


def assign_variant(student_id: int, *, enabled: bool = True, treatment_percent: int = 50) -> str:
    """Stable A/B bucket per student: ``A`` control, ``B`` treatment."""
    if not enabled:
        return VARIANT_TREATMENT
    percent = max(0, min(100, int(treatment_percent)))
    if percent == 0:
        return VARIANT_CONTROL
    if percent >= 100:
        return VARIANT_TREATMENT
    digest = hashlib.sha256(f"edumate:recommend:{student_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100
    return VARIANT_TREATMENT if bucket < percent else VARIANT_CONTROL


def _coerce_now(now: Any) -> datetime:
    if now is None:
        return datetime.now(UTC)
    if isinstance(now, str):
        now = datetime.fromisoformat(now.replace("Z", "+00:00"))
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    return now


def _as_aware(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value


def freshness_bonus(created_at: Any, now: Any = None) -> float:
    created = _as_aware(created_at)
    if created is None:
        return 0.0
    current = _coerce_now(now)
    days = max(0.0, (current - created).total_seconds() / 86400.0)
    if days >= FRESHNESS_DAYS:
        return 0.0
    return round((1.0 - days / FRESHNESS_DAYS) * FRESHNESS_WEIGHT, 4)


def popularity_score(popularity: Any) -> float:
    raw = max(0, int(popularity or 0))
    if raw == 0:
        return 0.0
    return round(min(1.0, math.log1p(raw) / math.log1p(200)) * POPULARITY_WEIGHT, 4)


def score_candidate(candidate: dict[str, Any], *, variant: str, now: Any = None) -> float:
    channel = candidate.get("channel")
    weight = CHANNEL_WEIGHTS.get(channel, 10.0)
    relevance = max(0.0, min(1.0, float(candidate.get("relevance") or 0.0)))
    score = weight * (0.6 + 0.4 * relevance)
    score += popularity_score(candidate.get("popularity", 0))
    score += freshness_bonus(candidate.get("created_at"), now)
    if variant == VARIANT_TREATMENT:
        extra_channels = max(0, len(candidate.get("channels") or [channel]) - 1)
        score += MULTI_CHANNEL_BONUS * extra_channels
    return round(score, 2)


def merge_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate candidates by material, keeping the highest-priority channel."""
    merged: dict[int, dict[str, Any]] = {}
    for candidate in candidates:
        material_id = int(candidate["material_id"])
        channel = candidate["channel"]
        existing = merged.get(material_id)
        if existing is None:
            item = dict(candidate)
            item["channels"] = [channel]
            merged[material_id] = item
            continue

        channels = existing["channels"]
        if channel not in channels:
            channels.append(channel)
        existing_relevance = float(existing.get("relevance") or 0.0)
        candidate_relevance = float(candidate.get("relevance") or 0.0)
        if CHANNEL_PRIORITY.get(channel, 0) > CHANNEL_PRIORITY.get(existing["channel"], 0):
            item = dict(candidate)
            item["channels"] = channels
            if existing_relevance > candidate_relevance:
                item["relevance"] = existing_relevance
            merged[material_id] = item
        elif candidate_relevance > existing_relevance:
            existing["relevance"] = candidate_relevance
    return list(merged.values())


def rank_candidates(
    candidates: list[dict[str, Any]], *, variant: str, now: Any = None
) -> list[dict[str, Any]]:
    """Score candidates and sort deterministically (score desc, material id asc)."""
    enriched: list[dict[str, Any]] = []
    for candidate in candidates:
        item = dict(candidate)
        item["score"] = score_candidate(item, variant=variant, now=now)
        enriched.append(item)
    enriched.sort(key=lambda item: (-float(item["score"]), int(item["material_id"])))
    return enriched


def diversify(
    candidates: list[dict[str, Any]],
    limit: int,
    *,
    max_per_course: int = MAX_PER_COURSE,
) -> list[dict[str, Any]]:
    """Greedy re-rank keeping at most ``max_per_course`` items per course.

    Candidates are assumed to be already sorted by score. When the capped pass
    cannot fill ``limit``, remaining items are appended in score order.
    """
    if limit <= 0:
        return []
    selected: list[dict[str, Any]] = []
    overflow: list[dict[str, Any]] = []
    counts: dict[Any, int] = {}
    for candidate in candidates:
        course_id = candidate.get("course_id")
        key = ("course", int(course_id)) if course_id is not None else ("personal",)
        if counts.get(key, 0) < max_per_course:
            selected.append(candidate)
            counts[key] = counts.get(key, 0) + 1
            if len(selected) >= limit:
                return selected
        else:
            overflow.append(candidate)
    for candidate in overflow:
        if len(selected) >= limit:
            break
        selected.append(candidate)
    return selected
