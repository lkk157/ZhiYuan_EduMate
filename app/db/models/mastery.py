"""Learning behavior events and per-student knowledge mastery."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import ID_TYPE, Base, PkMixin, TimestampMixin

EVENT_MATERIAL_VIEW = "material_view"
EVENT_MATERIAL_DOWNLOAD = "material_download"
EVENT_MATERIAL_COMPLETE = "material_complete"
EVENT_EXERCISE_ANSWER = "exercise_answer"
EVENT_QA_ASK = "qa_ask"

LEARNING_EVENT_TYPES = {
    EVENT_MATERIAL_VIEW,
    EVENT_MATERIAL_DOWNLOAD,
    EVENT_MATERIAL_COMPLETE,
    EVENT_EXERCISE_ANSWER,
    EVENT_QA_ASK,
}

EVENT_LABELS = {
    EVENT_MATERIAL_VIEW: "浏览资料",
    EVENT_MATERIAL_DOWNLOAD: "下载资料",
    EVENT_MATERIAL_COMPLETE: "完成资料",
    EVENT_EXERCISE_ANSWER: "习题作答",
    EVENT_QA_ASK: "知识问答",
}

# Cold-start value for a knowledge point that has no behaviour record yet.
MASTERY_PRIOR = 0.25


class LearningEvent(PkMixin, TimestampMixin, Base):
    """Append-only behaviour log; dedup_key makes ingestion idempotent."""

    __tablename__ = "learning_events"
    __table_args__ = (
        UniqueConstraint("student_id", "dedup_key", name="uq_learning_event_student_dedup"),
    )

    student_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    course_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    material_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("materials.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    exercise_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("exercises.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    knowledge_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledges.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    knowledge_base_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledge_bases.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dedup_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class KnowledgeMastery(PkMixin, TimestampMixin, Base):
    """Latest mastery estimate per student and knowledge point."""

    __tablename__ = "knowledge_mastery"
    __table_args__ = (
        UniqueConstraint("student_id", "knowledge_id", name="uq_mastery_student_knowledge"),
    )

    student_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    knowledge_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledges.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[int] = mapped_column(
        ID_TYPE,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mastery: Mapped[float] = mapped_column(Float, default=MASTERY_PRIOR, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    study_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_event_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_event_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
