"""Recommendation impression logs and student feedback."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import ID_TYPE, Base, PkMixin, TimestampMixin

FEEDBACK_CLICK = "click"
FEEDBACK_LIKE = "like"
FEEDBACK_DISLIKE = "dislike"

FEEDBACK_ACTIONS = {FEEDBACK_CLICK, FEEDBACK_LIKE, FEEDBACK_DISLIKE}

# Feedback that removes a material from future recommendation lists.
EXCLUDING_FEEDBACK = {FEEDBACK_DISLIKE}


class RecommendLog(PkMixin, TimestampMixin, Base):
    """One shown recommendation item per request, plus the student's feedback."""

    __tablename__ = "recommend_logs"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "request_id",
            "material_id",
            name="uq_recommend_log_request_material",
        ),
    )

    student_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    variant: Mapped[str] = mapped_column(String(8), default="B", nullable=False)
    material_id: Mapped[int] = mapped_column(
        ID_TYPE, ForeignKey("materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("courses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    knowledge_id: Mapped[int | None] = mapped_column(
        ID_TYPE,
        ForeignKey("knowledges.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    channel: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    rank: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    feedback: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
