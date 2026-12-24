"""Pure grading rules for exercise types.

Kept free of database access so unit tests can exercise every scoring branch.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any

from app.core.errors import ValidationError
from app.db.models.exercise import (
    EXERCISE_TYPE_JUDGE,
    EXERCISE_TYPE_MULTIPLE,
    EXERCISE_TYPE_SHORT,
    EXERCISE_TYPE_SINGLE,
    JUDGE_FALSE,
    JUDGE_TRUE,
    JUDGE_VALUES,
)

PARTIAL_MULTIPLE_SCORE = 50
SHORT_PASS_SCORE = 60
MAX_SHORT_ANSWER_LENGTH = 2000

_SIMILARITY_STRIP_PATTERN = r"[\s，,。.；;：:！!？?、\"'“”‘’（）()【】\[\]《》<>…—\-_/\\]+"

_JUDGE_ALIASES = {
    "true": JUDGE_TRUE,
    "false": JUDGE_FALSE,
    "t": JUDGE_TRUE,
    "f": JUDGE_FALSE,
    "1": JUDGE_TRUE,
    "0": JUDGE_FALSE,
    "对": JUDGE_TRUE,
    "错": JUDGE_FALSE,
    "正确": JUDGE_TRUE,
    "错误": JUDGE_FALSE,
}


def normalize_key(value: Any) -> str:
    return str(value or "").strip().upper()


def normalize_text(value: Any) -> str:
    """Lowercase and drop whitespace so short answers ignore formatting."""
    return re.sub(r"\s+", "", str(value or "").strip().lower())


def option_keys(exercise: Any) -> list[str]:
    return [
        normalize_key(item.get("key"))
        for item in (exercise.options_json or [])
        if isinstance(item, dict) and normalize_key(item.get("key"))
    ]


def normalize_choice_keys(answer: Any) -> list[str]:
    if isinstance(answer, str):
        raw = [answer]
    elif isinstance(answer, (list, tuple, set)):
        raw = list(answer)
    else:
        raise ValidationError("答案格式不正确")
    keys: list[str] = []
    for item in raw:
        key = normalize_key(item)
        if not key:
            continue
        if key not in keys:
            keys.append(key)
    if not keys:
        raise ValidationError("请选择答案")
    return keys


def matched_short_keywords(exercise: Any, answer: Any) -> list[str]:
    keywords = [str(item) for item in (exercise.keywords_json or []) if str(item).strip()]
    normalized_answer = normalize_text(answer)
    return [keyword for keyword in keywords if normalize_text(keyword) in normalized_answer]


def short_similarity_score(student_answer: Any, reference_answer: Any) -> int:
    """Fallback score when a short question has no keywords and no LLM grade."""
    student = re.sub(_SIMILARITY_STRIP_PATTERN, "", str(student_answer or "").lower())
    reference = re.sub(_SIMILARITY_STRIP_PATTERN, "", str(reference_answer or "").lower())
    if not student or not reference:
        return 0
    if student == reference or reference in student:
        return 100
    if student in reference:
        return round(100 * len(student) / len(reference))
    return round(100 * SequenceMatcher(None, student, reference).ratio())


def grade_exercise(exercise: Any, answer: Any) -> dict[str, Any]:
    """Validate ``answer`` and return the normalized answer, score and verdict."""
    exercise_type = exercise.type

    if exercise_type == EXERCISE_TYPE_SINGLE:
        if not isinstance(answer, str):
            raise ValidationError("单选题答案格式不正确")
        key = normalize_key(answer)
        if key not in option_keys(exercise):
            raise ValidationError("答案不在选项范围内")
        correct = normalize_key(exercise.correct_answer_json)
        score = 100 if key == correct else 0
        return {
            "answer": key,
            "score": score,
            "is_correct": score == 100,
            "matched_keywords": None,
        }

    if exercise_type == EXERCISE_TYPE_MULTIPLE:
        if not isinstance(answer, (list, tuple)):
            raise ValidationError("多选题答案需为选项列表")
        selected = normalize_choice_keys(answer)
        allowed = set(option_keys(exercise))
        if any(key not in allowed for key in selected):
            raise ValidationError("答案包含无效选项")
        chosen = sorted(selected)
        correct = sorted(normalize_choice_keys(exercise.correct_answer_json))
        if chosen == correct:
            score = 100
        elif set(chosen) < set(correct):
            score = PARTIAL_MULTIPLE_SCORE
        else:
            score = 0
        return {
            "answer": chosen,
            "score": score,
            "is_correct": score == 100,
            "matched_keywords": None,
        }

    if exercise_type == EXERCISE_TYPE_JUDGE:
        if not isinstance(answer, str):
            raise ValidationError("判断题答案格式不正确")
        value = _JUDGE_ALIASES.get(answer.strip().lower(), "")
        if value not in JUDGE_VALUES:
            raise ValidationError("判断题答案应为 true 或 false")
        expected = _JUDGE_ALIASES.get(str(exercise.correct_answer_json).strip().lower(), "")
        score = 100 if value == expected else 0
        return {
            "answer": value,
            "score": score,
            "is_correct": score == 100,
            "matched_keywords": None,
        }

    if exercise_type == EXERCISE_TYPE_SHORT:
        if not isinstance(answer, str):
            raise ValidationError("简答题答案格式不正确")
        text = answer.strip()
        if not text:
            raise ValidationError("请填写答案")
        if len(text) > MAX_SHORT_ANSWER_LENGTH:
            raise ValidationError("答案过长")
        keywords = [str(item) for item in (exercise.keywords_json or []) if str(item).strip()]
        matched = matched_short_keywords(exercise, text)
        if keywords:
            score = round(100 * len(matched) / len(keywords))
        else:
            score = short_similarity_score(text, exercise.correct_answer_json)
        return {
            "answer": text,
            "score": score,
            "is_correct": score >= SHORT_PASS_SCORE,
            "matched_keywords": matched,
        }

    raise ValidationError("不支持的题型")
