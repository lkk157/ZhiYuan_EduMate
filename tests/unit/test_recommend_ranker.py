"""Unit tests for deterministic recommendation ranking helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.services import recommend_ranker as ranker

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=UTC)


def candidate(
    material_id: int,
    *,
    channel: str,
    course_id: int | None = 1,
    relevance: float = 1.0,
    popularity: int = 0,
    created_at=None,
    channels: list[str] | None = None,
) -> dict:
    return {
        "material_id": material_id,
        "course_id": course_id,
        "channel": channel,
        "channels": channels or [channel],
        "relevance": relevance,
        "popularity": popularity,
        "created_at": created_at or NOW,
    }


def test_assign_variant_is_stable_and_respects_percent_bounds():
    for student_id in (1, 7, 42, 1000):
        first = ranker.assign_variant(student_id, enabled=True, treatment_percent=50)
        second = ranker.assign_variant(student_id, enabled=True, treatment_percent=50)
        assert first == second
        assert first in {ranker.VARIANT_CONTROL, ranker.VARIANT_TREATMENT}

    assert ranker.assign_variant(1, enabled=True, treatment_percent=0) == "A"
    assert ranker.assign_variant(1, enabled=True, treatment_percent=100) == "B"
    assert ranker.assign_variant(1, enabled=False, treatment_percent=0) == "B"


def test_assign_variant_splits_students_roughly_in_half():
    variants = [
        ranker.assign_variant(student_id, enabled=True, treatment_percent=50)
        for student_id in range(1, 1001)
    ]
    treatment = variants.count(ranker.VARIANT_TREATMENT)
    assert 350 <= treatment <= 650
    assert set(variants) == {"A", "B"}


def test_merge_candidates_keeps_priority_channel_and_records_all_channels():
    merged = ranker.merge_candidates(
        [
            candidate(1, channel="hot", relevance=0.0, popularity=10),
            candidate(1, channel="weak_knowledge", relevance=0.8, popularity=10),
            candidate(1, channel="similar", relevance=0.5, popularity=10),
            candidate(2, channel="hot", popularity=90),
        ]
    )
    by_id = {item["material_id"]: item for item in merged}
    assert set(by_id) == {1, 2}
    assert by_id[1]["channel"] == "weak_knowledge"
    assert by_id[1]["relevance"] == 0.8
    assert set(by_id[1]["channels"]) == {"hot", "weak_knowledge", "similar"}
    assert by_id[2]["channels"] == ["hot"]


def test_rank_candidates_prefers_weak_knowledge_and_is_deterministic():
    candidates = ranker.merge_candidates(
        [
            candidate(10, channel="hot", relevance=0.0, popularity=80),
            candidate(20, channel="weak_knowledge", relevance=0.8, popularity=10),
            candidate(30, channel="hot", relevance=0.0, popularity=80),
        ]
    )
    ranked = ranker.rank_candidates(candidates, variant="B", now=NOW)
    assert ranked[0]["material_id"] == 20
    assert ranked[0]["channel"] == "weak_knowledge"
    # Equal scores fall back to ascending material id for stable ordering.
    assert [item["material_id"] for item in ranked[1:]] == [10, 30]
    again = ranker.rank_candidates(candidates, variant="B", now=NOW)
    assert [item["material_id"] for item in again] == [item["material_id"] for item in ranked]


def test_treatment_boosts_multi_channel_candidates_but_control_does_not():
    single = candidate(1, channel="hot", channels=["hot"])
    multi = candidate(2, channel="hot", channels=["hot", "weak_knowledge"])
    control = ranker.rank_candidates([single, multi], variant=ranker.VARIANT_CONTROL, now=NOW)
    assert control[0]["score"] == control[1]["score"]
    treatment = ranker.rank_candidates([single, multi], variant=ranker.VARIANT_TREATMENT, now=NOW)
    multi_score = next(item["score"] for item in treatment if item["material_id"] == 2)
    single_score = next(item["score"] for item in treatment if item["material_id"] == 1)
    assert multi_score == single_score + ranker.MULTI_CHANNEL_BONUS


def test_freshness_and_popularity_are_monotonic():
    assert ranker.freshness_bonus(NOW, NOW) == ranker.FRESHNESS_WEIGHT
    assert ranker.freshness_bonus(NOW - timedelta(days=31), NOW) == 0.0
    mid = ranker.freshness_bonus(NOW - timedelta(days=15), NOW)
    assert 0 < mid < ranker.FRESHNESS_WEIGHT
    assert ranker.popularity_score(0) == 0.0
    assert ranker.popularity_score(200) > ranker.popularity_score(10) > 0
    assert ranker.popularity_score(1_000_000) == ranker.POPULARITY_WEIGHT


def test_diversify_caps_items_per_course_and_fills_overflow():
    ranked = [
        {"material_id": 1, "course_id": 1, "score": 90},
        {"material_id": 2, "course_id": 1, "score": 80},
        {"material_id": 3, "course_id": 1, "score": 70},
        {"material_id": 4, "course_id": 2, "score": 60},
        {"material_id": 5, "course_id": 2, "score": 50},
        {"material_id": 6, "course_id": None, "score": 40},
        {"material_id": 7, "course_id": None, "score": 30},
        {"material_id": 8, "course_id": None, "score": 20},
    ]
    selected = ranker.diversify(ranked, limit=4, max_per_course=2)
    assert [item["material_id"] for item in selected] == [1, 2, 4, 5]

    # Limit larger than capped capacity: overflow is appended in score order.
    selected_all = ranker.diversify(ranked, limit=10, max_per_course=2)
    assert len(selected_all) == 8
    assert [item["material_id"] for item in selected_all[:6]] == [1, 2, 4, 5, 6, 7]
    assert ranker.diversify(ranked, limit=0) == []


def test_channel_labels_cover_all_channels():
    for channel in (
        ranker.CHANNEL_WEAK,
        ranker.CHANNEL_HOT,
        ranker.CHANNEL_SAME_CHAPTER,
        ranker.CHANNEL_SIMILAR,
        ranker.CHANNEL_PERSONAL,
        ranker.CHANNEL_MANUAL,
    ):
        assert channel in ranker.CHANNEL_LABELS
        assert channel in ranker.CHANNEL_PRIORITY or channel == ranker.CHANNEL_MANUAL
