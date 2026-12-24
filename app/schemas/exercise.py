"""Exercise bank requests and response serializers."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.db.models.exercise import EXERCISE_TYPE_SHORT, AnswerRecord, Exercise
from app.services.exercise_grading import matched_short_keywords


class ExerciseOption(BaseModel):
    key: str = Field(min_length=1, max_length=4)
    text: str = Field(min_length=1, max_length=500)


class ExerciseCreateRequest(BaseModel):
    course_id: int = Field(ge=1)
    chapter_id: int | None = Field(default=None, ge=1)
    knowledge_id: int | None = Field(default=None, ge=1)
    type: Literal["single", "multiple", "judge", "short"]
    stem: str = Field(min_length=2, max_length=2000)
    options: list[ExerciseOption] | None = Field(default=None, max_length=8)
    correct_answer: str | list[str]
    keywords: list[str] | None = Field(default=None, max_length=20)
    analysis: str | None = Field(default=None, max_length=2000)
    difficulty: int = Field(default=3, ge=1, le=5)

    @field_validator("stem")
    @classmethod
    def strip_stem(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("题干至少 2 个字符")
        return value


class ExerciseUpdateRequest(BaseModel):
    chapter_id: int | None = Field(default=None, ge=1)
    knowledge_id: int | None = Field(default=None, ge=1)
    type: Literal["single", "multiple", "judge", "short"] | None = None
    stem: str | None = Field(default=None, min_length=2, max_length=2000)
    options: list[ExerciseOption] | None = Field(default=None, max_length=8)
    correct_answer: str | list[str] | None = None
    keywords: list[str] | None = Field(default=None, max_length=20)
    analysis: str | None = Field(default=None, max_length=2000)
    difficulty: int | None = Field(default=None, ge=1, le=5)

    @field_validator("stem")
    @classmethod
    def strip_stem(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) < 2:
            raise ValueError("题干至少 2 个字符")
        return value


class ExerciseSubmitRequest(BaseModel):
    answer: str | list[str]


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


def exercise_out(
    exercise: Exercise,
    *,
    include_answer: bool,
    record: AnswerRecord | None = None,
    matched_keywords: list[str] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": exercise.id,
        "course_id": exercise.course_id,
        "course_title": exercise.course.title if exercise.course else None,
        "chapter_id": exercise.chapter_id,
        "chapter_title": exercise.chapter.title if exercise.chapter else None,
        "knowledge_id": exercise.knowledge_id,
        "knowledge_title": exercise.knowledge.name if exercise.knowledge else None,
        "type": exercise.type,
        "stem": exercise.stem,
        "options": exercise.options_json or [],
        "difficulty": exercise.difficulty,
        "created_at": _iso(exercise.created_at),
        "updated_at": _iso(exercise.updated_at),
        "answered": record is not None,
    }
    if include_answer:
        payload.update(
            {
                "correct_answer": exercise.correct_answer_json,
                "keywords": exercise.keywords_json or [],
                "analysis": exercise.analysis,
            }
        )
    if record is not None:
        payload.update(
            {
                "my_answer": record.answer_json,
                "my_score": record.score,
                "is_correct": record.is_correct,
                "submitted_at": _iso(record.created_at),
            }
        )
        if exercise.type == EXERCISE_TYPE_SHORT:
            if matched_keywords is None:
                matched_keywords = matched_short_keywords(exercise, record.answer_json)
            payload["matched_keywords"] = matched_keywords
    return payload


def student_result_out(
    exercise: Exercise,
    record: AnswerRecord,
    matched_keywords: list[str] | None = None,
    grading_extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = exercise_out(
        exercise,
        include_answer=True,
        record=record,
        matched_keywords=matched_keywords,
    )
    if grading_extra:
        payload.update(grading_extra)
    return payload
