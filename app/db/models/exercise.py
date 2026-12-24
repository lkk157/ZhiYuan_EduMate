"""Course exercise bank and student answer records."""

from __future__ import annotations

from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import ID_TYPE, Base, PkMixin, TimestampMixin

EXERCISE_TYPE_SINGLE = "single"
EXERCISE_TYPE_MULTIPLE = "multiple"
EXERCISE_TYPE_JUDGE = "judge"
EXERCISE_TYPE_SHORT = "short"

EXERCISE_TYPES = {
    EXERCISE_TYPE_SINGLE,
    EXERCISE_TYPE_MULTIPLE,
    EXERCISE_TYPE_JUDGE,
    EXERCISE_TYPE_SHORT,
}

EXERCISE_CHOICE_TYPES = {EXERCISE_TYPE_SINGLE, EXERCISE_TYPE_MULTIPLE}

JUDGE_TRUE = "true"
JUDGE_FALSE = "false"
JUDGE_VALUES = {JUDGE_TRUE, JUDGE_FALSE}


class Exercise(PkMixin, TimestampMixin, Base):
    __tablename__ = "exercises"

    course_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("chapters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    knowledge_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledges.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_by_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("users.id"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    correct_answer_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    keywords_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    course = relationship("Course", lazy="selectin")
    chapter = relationship("Chapter", lazy="selectin")
    knowledge = relationship("Knowledge", lazy="selectin")
    created_by = relationship("User", foreign_keys=[created_by_id], lazy="selectin")


class AnswerRecord(PkMixin, TimestampMixin, Base):
    __tablename__ = "answer_records"
    __table_args__ = (
        UniqueConstraint("exercise_id", "student_id", name="uq_answer_record_exercise_student"),
    )

    exercise_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("exercises.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    answer_json: Mapped[Any] = mapped_column(JSON, nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    exercise = relationship("Exercise", lazy="selectin")
    student = relationship("User", foreign_keys=[student_id], lazy="selectin")
