"""Unit tests for local LLM response parsing."""

from __future__ import annotations

from app.services.llm_client import parse_grade, parse_keywords


def test_parse_keywords_accepts_list_and_dict_variants():
    assert parse_keywords('["划分", "平均", "泛化"]') == ["划分", "平均", "泛化"]
    assert parse_keywords('{"keywords": ["数据划分", "轮流验证"]}') == [
        "数据划分",
        "轮流验证",
    ]
    assert parse_keywords('{"关键词数组": ["1. 划分", "2、平均"]}') == ["划分", "平均"]
    assert parse_keywords('{"关键词": "划分,平均,泛化"}') == ["划分", "平均", "泛化"]


def test_parse_keywords_handles_plain_text_and_limits():
    raw = "划分、平均、泛化、评估、训练、验证、划分"
    keywords = parse_keywords(raw)
    assert keywords == ["划分", "平均", "泛化", "评估", "训练"]
    assert parse_keywords("") is None


def test_parse_grade_variants():
    result = parse_grade('{"score": 85, "is_correct": true, "reason": "要点齐全"}')
    assert result == {"score": 85, "is_correct": True, "feedback": "要点齐全"}

    chinese = parse_grade('{"得分": "80分", "是否正确": "是", "理由": "基本正确"}')
    assert chinese == {"score": 80, "is_correct": True, "feedback": "基本正确"}

    derived_correct = parse_grade('{"score": 45}')
    assert derived_correct["is_correct"] is False

    derived_score = parse_grade('{"correct": "false", "feedback": "答非所问"}')
    assert derived_score == {"score": 0, "is_correct": False, "feedback": "答非所问"}

    clamped = parse_grade('{"score": 150, "correct": true}')
    assert clamped["score"] == 100


def test_parse_grade_rejects_invalid_payloads():
    assert parse_grade("not json") is None
    assert parse_grade('["score"]') is None
    assert parse_grade('{"reason": "只有理由"}') is None
