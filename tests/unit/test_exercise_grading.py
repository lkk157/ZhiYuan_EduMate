"""Unit tests for exercise grading rules."""

from __future__ import annotations

import pytest

from app.core.errors import ValidationError
from app.db.models.exercise import Exercise
from app.services.exercise_grading import grade_exercise, matched_short_keywords

SINGLE_OPTIONS = [
    {"key": "A", "text": "有标签数据训练"},
    {"key": "B", "text": "无标签聚类"},
]


def make_exercise(
    exercise_type: str,
    *,
    options=None,
    correct_answer=None,
    keywords=None,
) -> Exercise:
    return Exercise(
        type=exercise_type,
        stem="测试题干",
        options_json=options,
        correct_answer_json=correct_answer,
        keywords_json=keywords,
    )


class TestSingleChoice:
    def setup_method(self):
        self.exercise = make_exercise("single", options=SINGLE_OPTIONS, correct_answer="A")

    def test_correct_answer_is_case_insensitive(self):
        result = grade_exercise(self.exercise, " a ")
        assert result["answer"] == "A"
        assert result["score"] == 100
        assert result["is_correct"] is True

    def test_wrong_answer_scores_zero(self):
        result = grade_exercise(self.exercise, "B")
        assert result["score"] == 0
        assert result["is_correct"] is False

    @pytest.mark.parametrize("answer", ["C", "", ["A"]])
    def test_invalid_answer_is_rejected(self, answer):
        with pytest.raises(ValidationError):
            grade_exercise(self.exercise, answer)


class TestMultipleChoice:
    def setup_method(self):
        self.exercise = make_exercise(
            "multiple",
            options=[
                {"key": "A", "text": "分类"},
                {"key": "B", "text": "聚类"},
                {"key": "C", "text": "回归"},
            ],
            correct_answer=["A", "C"],
        )

    def test_exact_match_scores_full_marks(self):
        result = grade_exercise(self.exercise, ["c", "A"])
        assert result["answer"] == ["A", "C"]
        assert result["score"] == 100
        assert result["is_correct"] is True

    def test_subset_without_wrong_choice_scores_half(self):
        result = grade_exercise(self.exercise, ["A"])
        assert result["score"] == 50
        assert result["is_correct"] is False

    def test_wrong_choice_scores_zero(self):
        result = grade_exercise(self.exercise, ["A", "B"])
        assert result["score"] == 0
        assert result["is_correct"] is False

    @pytest.mark.parametrize("answer", ["A", [], ["A", "D"]])
    def test_invalid_answers_are_rejected(self, answer):
        with pytest.raises(ValidationError):
            grade_exercise(self.exercise, answer)


class TestJudge:
    def setup_method(self):
        self.exercise = make_exercise("judge", correct_answer="true")

    def test_accepts_aliases(self):
        assert grade_exercise(self.exercise, "正确")["score"] == 100
        assert grade_exercise(self.exercise, " TRUE ")["score"] == 100

    def test_false_answer_scores_zero(self):
        result = grade_exercise(self.exercise, "false")
        assert result["score"] == 0
        assert result["is_correct"] is False

    def test_invalid_value_is_rejected(self):
        with pytest.raises(ValidationError):
            grade_exercise(self.exercise, "maybe")


class TestShortAnswer:
    def setup_method(self):
        self.exercise = make_exercise(
            "short",
            correct_answer="使用带标签数据训练模型并评估效果",
            keywords=["标签", "训练", "评估"],
        )

    def test_all_keywords_hit_full_score(self):
        result = grade_exercise(self.exercise, "用标签数据训练模型，再评估效果")
        assert result["score"] == 100
        assert result["is_correct"] is True
        assert result["matched_keywords"] == ["标签", "训练", "评估"]

    def test_two_of_three_hits_passes_with_partial_score(self):
        result = grade_exercise(self.exercise, "用标签数据训练模型")
        assert result["score"] == 67
        assert result["is_correct"] is True
        assert result["matched_keywords"] == ["标签", "训练"]

    def test_one_of_three_hits_fails(self):
        result = grade_exercise(self.exercise, "只提到了标签")
        assert result["score"] == 33
        assert result["is_correct"] is False

    def test_keyword_matching_ignores_case_and_spaces(self):
        exercise = make_exercise(
            "short", correct_answer="machine learning", keywords=["Machine Learning"]
        )
        result = grade_exercise(exercise, "This is machine   learning.")
        assert result["score"] == 100
        assert result["is_correct"] is True

    def test_matched_keywords_helper(self):
        assert matched_short_keywords(self.exercise, "训练与评估") == ["训练", "评估"]

    @pytest.mark.parametrize("answer", ["", "   ", ["标签"], "x" * 2001])
    def test_invalid_answer_is_rejected(self, answer):
        with pytest.raises(ValidationError):
            grade_exercise(self.exercise, answer)


class TestShortAnswerWithoutKeywords:
    def setup_method(self):
        self.exercise = make_exercise(
            "short",
            correct_answer="使用带标签数据训练模型并评估效果",
            keywords=None,
        )

    def test_exact_and_contained_answers_score_full_marks(self):
        exact = grade_exercise(self.exercise, "使用带标签数据训练模型并评估效果")
        assert exact["score"] == 100
        assert exact["is_correct"] is True
        assert exact["matched_keywords"] == []

        contained = grade_exercise(self.exercise, "具体做法是：使用带标签数据训练模型并评估效果。")
        assert contained["score"] == 100
        assert contained["is_correct"] is True

    def test_partial_substring_scores_ratio(self):
        result = grade_exercise(self.exercise, "使用带标签数据训练模型")
        assert 0 < result["score"] < 100
        assert result["is_correct"] == (result["score"] >= 60)
        assert result["matched_keywords"] == []

    def test_unrelated_answer_scores_low(self):
        result = grade_exercise(self.exercise, "今天天气很好")
        assert result["score"] < 60
        assert result["is_correct"] is False
