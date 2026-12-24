"""Unit tests for simplified BKT and mastery helpers."""

from __future__ import annotations

from app.db.models.mastery import MASTERY_PRIOR
from app.services.mastery_service import (
    bkt_update,
    clamp_mastery,
    mastery_level,
    study_boost,
)


def test_correct_increases_and_wrong_decreases_mastery():
    up = bkt_update(MASTERY_PRIOR, True)
    down = bkt_update(MASTERY_PRIOR, False)
    assert up > MASTERY_PRIOR > down
    assert 0.0 <= down <= 1.0
    assert 0.0 <= up <= 1.0


def test_repeated_outcomes_converge_to_boundaries():
    value = MASTERY_PRIOR
    for _ in range(5):
        value = bkt_update(value, True)
    assert value > 0.9
    assert value <= 1.0

    value = MASTERY_PRIOR
    for _ in range(5):
        value = bkt_update(value, False)
    assert value < MASTERY_PRIOR
    assert value < 0.2
    assert value >= 0.0


def test_boundary_values_are_always_clamped():
    assert clamp_mastery(-1) == 0.0
    assert clamp_mastery(2) == 1.0
    assert clamp_mastery("invalid") == MASTERY_PRIOR
    assert clamp_mastery(None) == MASTERY_PRIOR

    for prior in (-5, 0, 0.25, 0.5, 1, 5, None, "bad"):
        for correct in (True, False):
            value = bkt_update(prior, correct)
            assert 0.0 <= value <= 1.0

    assert bkt_update(1.0, True) == 1.0


def test_study_boost_is_small_and_bounded():
    boosted = study_boost(MASTERY_PRIOR)
    assert boosted > MASTERY_PRIOR
    assert boosted - MASTERY_PRIOR < 0.2
    assert study_boost(1.0) == 1.0
    assert 0.0 <= study_boost(-1) <= 1.0
    assert 0.0 <= study_boost(3) <= 1.0


def test_mastery_level_thresholds():
    assert mastery_level(0.2, observed=True) == "weak"
    assert mastery_level(0.2, observed=False) == "unobserved"
    assert mastery_level(0.39) == "weak"
    assert mastery_level(0.4) == "medium"
    assert mastery_level(0.69) == "medium"
    assert mastery_level(0.7) == "strong"
    assert mastery_level(1) == "strong"
