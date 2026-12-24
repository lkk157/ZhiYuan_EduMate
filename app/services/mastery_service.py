"""Learning behaviour ingestion and knowledge mastery estimation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import ForbiddenError, NotFoundError, ValidationError
from app.db.base import utc_now
from app.db.models.course import (
    COURSE_STATUS_APPROVED,
    Chapter,
    Course,
    CourseEnrollment,
    Knowledge,
)
from app.db.models.mastery import (
    EVENT_EXERCISE_ANSWER,
    EVENT_LABELS,
    EVENT_MATERIAL_COMPLETE,
    LEARNING_EVENT_TYPES,
    MASTERY_PRIOR,
    KnowledgeMastery,
    LearningEvent,
)
from app.schemas.mastery import learning_event_out

# Simplified Bayesian Knowledge Tracing parameters. They deliberately keep the
# update small so a single answer moves mastery by roughly 10-30 percentage
# points instead of jumping to certainty.
BKT_LEARN_PROB = 0.10
BKT_SLIP_PROB = 0.15
BKT_GUESS_PROB = 0.25

MASTERY_WEAK_THRESHOLD = 0.40
MASTERY_STRONG_THRESHOLD = 0.70

MASTERY_LEVEL_META: dict[str, dict[str, str]] = {
    "unobserved": {"label": "未评估", "type": "info"},
    "weak": {"label": "待加强", "type": "danger"},
    "medium": {"label": "巩固中", "type": "warning"},
    "strong": {"label": "已掌握", "type": "success"},
}

RECENT_EVENT_LIMIT = 10


def clamp_mastery(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return MASTERY_PRIOR
    return max(0.0, min(1.0, number))


def bkt_update(prior: Any, correct: bool) -> float:
    """One Bayesian Knowledge Tracing update, returned within [0, 1]."""
    p = clamp_mastery(prior)
    if correct:
        numerator = p * (1 - BKT_SLIP_PROB)
        denominator = numerator + (1 - p) * BKT_GUESS_PROB
    else:
        numerator = p * BKT_SLIP_PROB
        denominator = numerator + (1 - p) * (1 - BKT_GUESS_PROB)
    posterior = numerator / denominator if denominator > 0 else p
    next_value = posterior + (1 - posterior) * BKT_LEARN_PROB
    return clamp_mastery(next_value)


def study_boost(prior: Any) -> float:
    """Rule-based learning gain after finishing a material (one study trial)."""
    p = clamp_mastery(prior)
    return clamp_mastery(p + (1 - p) * BKT_LEARN_PROB)


def mastery_level(value: Any, *, observed: bool = True) -> str:
    if not observed:
        return "unobserved"
    number = clamp_mastery(value)
    if number < MASTERY_WEAK_THRESHOLD:
        return "weak"
    if number < MASTERY_STRONG_THRESHOLD:
        return "medium"
    return "strong"


def daily_dedup_key(prefix: str, target_id: int, now: datetime | None = None) -> str:
    moment = now or utc_now()
    return f"{prefix}:{target_id}:{moment.strftime('%Y-%m-%d')}"


async def record_event(
    db: AsyncSession,
    *,
    student_id: int,
    event_type: str,
    course_id: int | None = None,
    material_id: int | None = None,
    exercise_id: int | None = None,
    knowledge_id: int | None = None,
    knowledge_base_id: int | None = None,
    dedup_key: str | None = None,
    payload: dict[str, Any] | None = None,
) -> tuple[LearningEvent | None, bool]:
    """Queue a learning event; identical ``(student_id, dedup_key)`` is skipped.

    The caller owns the transaction so the event commits atomically with the
    action that produced it. Returns ``(event, created)``; when deduplicated
    ``created`` is False and the stored event is returned.
    """
    if event_type not in LEARNING_EVENT_TYPES:
        raise ValidationError(f"不支持的学习行为类型：{event_type}")
    if dedup_key is not None:
        existing = await db.scalar(
            select(LearningEvent).where(
                LearningEvent.student_id == student_id,
                LearningEvent.dedup_key == dedup_key,
            )
        )
        if existing is not None:
            return existing, False
    event = LearningEvent(
        student_id=student_id,
        event_type=event_type,
        course_id=course_id,
        material_id=material_id,
        exercise_id=exercise_id,
        knowledge_id=knowledge_id,
        knowledge_base_id=knowledge_base_id,
        dedup_key=dedup_key,
        payload_json=payload or {},
    )
    db.add(event)
    return event, True


async def _find_mastery(
    db: AsyncSession, *, student_id: int, knowledge_id: int
) -> KnowledgeMastery | None:
    return await db.scalar(
        select(KnowledgeMastery).where(
            KnowledgeMastery.student_id == student_id,
            KnowledgeMastery.knowledge_id == knowledge_id,
        )
    )


def _new_mastery_row(student_id: int, knowledge: Knowledge) -> KnowledgeMastery:
    return KnowledgeMastery(
        student_id=student_id,
        knowledge_id=knowledge.id,
        course_id=knowledge.course_id,
        mastery=MASTERY_PRIOR,
        attempt_count=0,
        correct_count=0,
        study_count=0,
    )


async def apply_exercise_answer(
    db: AsyncSession,
    *,
    student_id: int,
    exercise: Any,
    is_correct: bool,
    now: datetime | None = None,
) -> KnowledgeMastery | None:
    """Apply one answer observation to the exercise's knowledge point."""
    if getattr(exercise, "knowledge_id", None) is None:
        return None
    knowledge = await db.get(Knowledge, exercise.knowledge_id)
    if knowledge is None:
        return None

    row = await _find_mastery(db, student_id=student_id, knowledge_id=knowledge.id)
    if row is None:
        row = _new_mastery_row(student_id, knowledge)
        db.add(row)
    row.mastery = round(bkt_update(row.mastery, is_correct), 4)
    row.attempt_count = int(row.attempt_count or 0) + 1
    row.correct_count = int(row.correct_count or 0) + (1 if is_correct else 0)
    row.last_event_at = now or utc_now()
    row.last_event_type = EVENT_EXERCISE_ANSWER
    return row


async def apply_material_complete(
    db: AsyncSession,
    *,
    student_id: int,
    material: Any,
    now: datetime | None = None,
) -> int:
    """Rule-based study boost after completing a material.

    A material linked to one knowledge point boosts that point; a material
    linked only to a chapter boosts every knowledge point of that chapter.
    """
    targets: list[Knowledge] = []
    if material.knowledge_id is not None:
        knowledge = await db.get(Knowledge, material.knowledge_id)
        if knowledge is not None:
            targets.append(knowledge)
    elif material.chapter_id is not None:
        targets = list(
            await db.scalars(
                select(Knowledge)
                .where(Knowledge.chapter_id == material.chapter_id)
                .order_by(Knowledge.id)
            )
        )

    timestamp = now or utc_now()
    for knowledge in targets:
        row = await _find_mastery(db, student_id=student_id, knowledge_id=knowledge.id)
        if row is None:
            row = _new_mastery_row(student_id, knowledge)
            db.add(row)
        row.mastery = round(study_boost(row.mastery), 4)
        row.study_count = int(row.study_count or 0) + 1
        row.last_event_at = timestamp
        row.last_event_type = EVENT_MATERIAL_COMPLETE
    return len(targets)


async def _accessible_courses(
    db: AsyncSession, student_id: int, *, course_id: int | None = None
) -> list[Course]:
    stmt = (
        select(Course)
        .options(selectinload(Course.chapters).selectinload(Chapter.knowledges))
        .join(
            CourseEnrollment,
            and_(
                CourseEnrollment.course_id == Course.id,
                CourseEnrollment.student_id == student_id,
            ),
        )
        .where(Course.status == COURSE_STATUS_APPROVED)
        .order_by(Course.created_at.desc(), Course.id.desc())
    )
    if course_id is not None:
        stmt = stmt.where(Course.id == course_id)
    courses = list(await db.scalars(stmt))
    if course_id is not None and not courses:
        exists = await db.scalar(select(Course.id).where(Course.id == course_id))
        if exists is None:
            raise NotFoundError("课程不存在")
        raise ForbiddenError("无权访问该课程，请先加入课程")
    return courses


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


async def mastery_overview(
    db: AsyncSession,
    user: Any,
    *,
    course_id: int | None = None,
    include_events: bool = True,
) -> dict[str, Any]:
    """Knowledge-point mastery tree for a student's enrolled courses."""
    courses = await _accessible_courses(db, user.id, course_id=course_id)
    course_ids = [course.id for course in courses]
    rows: dict[int, KnowledgeMastery] = {}
    if course_ids:
        records = await db.scalars(
            select(KnowledgeMastery).where(
                KnowledgeMastery.student_id == user.id,
                KnowledgeMastery.course_id.in_(course_ids),
            )
        )
        rows = {record.knowledge_id: record for record in records}

    course_payloads: list[dict[str, Any]] = []
    total_knowledge = total_observed = total_weak = 0
    total_mastery = 0.0

    for course in courses:
        chapters_payload: list[dict[str, Any]] = []
        course_knowledge = course_observed = course_weak = 0
        course_mastery_sum = 0.0
        for chapter in course.chapters:
            knowledge_payloads: list[dict[str, Any]] = []
            chapter_sum = 0.0
            for knowledge in chapter.knowledges:
                row = rows.get(knowledge.id)
                observed = row is not None
                value = clamp_mastery(row.mastery) if row is not None else MASTERY_PRIOR
                level = mastery_level(value, observed=observed)
                chapter_sum += value
                course_mastery_sum += value
                course_knowledge += 1
                if observed:
                    course_observed += 1
                    if value < MASTERY_WEAK_THRESHOLD:
                        course_weak += 1
                knowledge_payloads.append(
                    {
                        "knowledge_id": knowledge.id,
                        "name": knowledge.name,
                        "description": knowledge.description,
                        "difficulty": knowledge.difficulty,
                        "mastery": round(value, 4),
                        "percent": int(round(value * 100)),
                        "level": level,
                        "level_label": MASTERY_LEVEL_META[level]["label"],
                        "observed": observed,
                        "attempt_count": int(row.attempt_count or 0) if row else 0,
                        "correct_count": int(row.correct_count or 0) if row else 0,
                        "study_count": int(row.study_count or 0) if row else 0,
                        "last_event_at": _iso(row.last_event_at) if row else None,
                        "last_event_type": row.last_event_type if row else None,
                        "last_event_label": (
                            EVENT_LABELS.get(row.last_event_type)
                            if row and row.last_event_type
                            else None
                        ),
                    }
                )
            chapter_count = len(chapter.knowledges)
            chapters_payload.append(
                {
                    "id": chapter.id,
                    "title": chapter.title,
                    "description": chapter.description,
                    "order_no": chapter.order_no,
                    "knowledge_count": chapter_count,
                    "average_mastery": (
                        round(chapter_sum / chapter_count, 4) if chapter_count else None
                    ),
                    "knowledges": knowledge_payloads,
                }
            )
        chapters_payload.sort(key=lambda item: (item["order_no"], item["id"]))
        total_knowledge += course_knowledge
        total_observed += course_observed
        total_weak += course_weak
        total_mastery += course_mastery_sum
        course_payloads.append(
            {
                "course_id": course.id,
                "title": course.title,
                "description": course.description,
                "chapter_count": len(course.chapters),
                "knowledge_count": course_knowledge,
                "average_mastery": (
                    round(course_mastery_sum / course_knowledge, 4) if course_knowledge else None
                ),
                "observed_count": course_observed,
                "weak_count": course_weak,
                "chapters": chapters_payload,
            }
        )

    summary = {
        "course_count": len(courses),
        "knowledge_count": total_knowledge,
        "observed_count": total_observed,
        "unobserved_count": total_knowledge - total_observed,
        "weak_count": total_weak,
        "average_mastery": (round(total_mastery / total_knowledge, 4) if total_knowledge else None),
        "prior": MASTERY_PRIOR,
        "weak_threshold": MASTERY_WEAK_THRESHOLD,
        "strong_threshold": MASTERY_STRONG_THRESHOLD,
    }

    recent_events: list[dict[str, Any]] = []
    if include_events:
        event_stmt = select(LearningEvent).where(LearningEvent.student_id == user.id)
        if course_id is not None:
            event_stmt = event_stmt.where(LearningEvent.course_id == course_id)
        events = (
            await db.scalars(
                event_stmt.order_by(LearningEvent.created_at.desc(), LearningEvent.id.desc()).limit(
                    RECENT_EVENT_LIMIT
                )
            )
        ).all()
        recent_events = [learning_event_out(event) for event in events]

    return {
        "summary": summary,
        "courses": course_payloads,
        "recent_events": recent_events,
        "levels": MASTERY_LEVEL_META,
    }


async def student_mastery_stats(db: AsyncSession, user: Any) -> dict[str, Any]:
    """Compact mastery stats used by the student home aggregate."""
    overview = await mastery_overview(db, user, include_events=False)
    summary = overview["summary"]
    return {
        "average_mastery": summary["average_mastery"],
        "knowledge_count": summary["knowledge_count"],
        "observed_count": summary["observed_count"],
        "weak_count": summary["weak_count"],
    }
