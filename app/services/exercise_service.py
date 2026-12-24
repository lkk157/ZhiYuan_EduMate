"""Exercise bank management, student practice and grading persistence."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.db.base import utc_now
from app.db.models.course import (
    COURSE_STATUS_APPROVED,
    Chapter,
    Course,
    CourseEnrollment,
    Knowledge,
)
from app.db.models.exercise import (
    EXERCISE_CHOICE_TYPES,
    EXERCISE_TYPE_JUDGE,
    EXERCISE_TYPE_SHORT,
    EXERCISE_TYPE_SINGLE,
    EXERCISE_TYPES,
    JUDGE_VALUES,
    AnswerRecord,
    Exercise,
)
from app.db.models.mastery import EVENT_EXERCISE_ANSWER
from app.db.models.rbac import ROLE_ADMIN, ROLE_STUDENT, User
from app.services import course_service, mastery_service
from app.services.audit_service import (
    ACTION_EXERCISE_CREATE,
    ACTION_EXERCISE_DELETE,
    ACTION_EXERCISE_IMPORT,
    ACTION_EXERCISE_UPDATE,
    record_audit,
)
from app.services.exercise_docx import (
    MAX_IMPORT_FILE_BYTES,
    parse_docx_questions,
    validate_docx_filename,
)
from app.services.exercise_grading import grade_exercise, normalize_key
from app.services.llm_client import LLMClient

EXERCISE_LOAD = (
    selectinload(Exercise.course),
    selectinload(Exercise.chapter),
    selectinload(Exercise.knowledge),
    selectinload(Exercise.created_by),
)

ANSWER_LOAD = (
    selectinload(AnswerRecord.exercise).selectinload(Exercise.course),
    selectinload(AnswerRecord.exercise).selectinload(Exercise.chapter),
    selectinload(AnswerRecord.exercise).selectinload(Exercise.knowledge),
)

OPTION_KEY_PATTERN = re.compile(r"^[A-Z]$")
MIN_OPTIONS = 2
MAX_OPTIONS = 8
MAX_KEYWORDS = 20
MAX_KEYWORD_LENGTH = 50


def _clean_text(value: Any) -> str:
    return str(value or "").strip()


def _normalize_options(raw_options: Any) -> list[dict[str, str]]:
    if not isinstance(raw_options, (list, tuple)):
        raise ValidationError("选择题必须提供选项")
    if not (MIN_OPTIONS <= len(raw_options) <= MAX_OPTIONS):
        raise ValidationError(f"选项数量需为 {MIN_OPTIONS}-{MAX_OPTIONS} 个")
    options: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw_options:
        if isinstance(item, dict):
            key = item.get("key")
            text = item.get("text")
        else:
            key = getattr(item, "key", None)
            text = getattr(item, "text", None)
        normalized_key = normalize_key(key)
        normalized_text = _clean_text(text)
        if not OPTION_KEY_PATTERN.match(normalized_key):
            raise ValidationError("选项标识需为单个字母（如 A、B、C）")
        if not normalized_text:
            raise ValidationError("选项内容不能为空")
        if len(normalized_text) > 500:
            raise ValidationError("选项内容不能超过 500 个字符")
        if normalized_key in seen:
            raise ValidationError("选项标识不能重复")
        seen.add(normalized_key)
        options.append({"key": normalized_key, "text": normalized_text})
    return options


def _normalize_keywords(raw_keywords: Any) -> list[str]:
    """Keywords are optional; empty means LLM/similarity grading at submit time."""
    if raw_keywords is None:
        return []
    if not isinstance(raw_keywords, (list, tuple)):
        raise ValidationError("判分关键词需为字符串列表")
    keywords: list[str] = []
    for item in raw_keywords:
        keyword = _clean_text(item)
        if not keyword:
            continue
        if len(keyword) > MAX_KEYWORD_LENGTH:
            raise ValidationError(f"关键词长度不能超过 {MAX_KEYWORD_LENGTH} 个字符")
        if keyword not in keywords:
            keywords.append(keyword)
    if len(keywords) > MAX_KEYWORDS:
        raise ValidationError(f"判分关键词最多 {MAX_KEYWORDS} 个")
    return keywords


def normalize_exercise_payload(
    *,
    exercise_type: Any,
    stem: Any,
    options: Any,
    correct_answer: Any,
    keywords: Any,
    analysis: Any,
    difficulty: Any,
) -> dict[str, Any]:
    """Validate fields for one exercise type and return normalized columns."""
    if exercise_type not in EXERCISE_TYPES:
        raise ValidationError("不支持的题型")

    normalized_stem = _clean_text(stem)
    if len(normalized_stem) < 2 or len(normalized_stem) > 2000:
        raise ValidationError("题干长度需为 2-2000 个字符")

    try:
        normalized_difficulty = int(difficulty)
    except (TypeError, ValueError) as exc:
        raise ValidationError("难度需为 1-5 的整数") from exc
    if not 1 <= normalized_difficulty <= 5:
        raise ValidationError("难度需为 1-5 的整数")

    normalized_analysis = _clean_text(analysis) or None
    if normalized_analysis and len(normalized_analysis) > 2000:
        raise ValidationError("题目解析不能超过 2000 个字符")

    normalized_options: list[dict[str, str]] | None = None
    normalized_keywords: list[str] | None = None
    correct: Any

    if exercise_type in EXERCISE_CHOICE_TYPES:
        normalized_options = _normalize_options(options)
        keys = {item["key"] for item in normalized_options}
        if exercise_type == EXERCISE_TYPE_SINGLE:
            if not isinstance(correct_answer, str):
                raise ValidationError("单选题正确答案需为单个选项标识")
            key = normalize_key(correct_answer)
            if key not in keys:
                raise ValidationError("单选题正确答案必须来自选项")
            correct = key
        else:
            if not isinstance(correct_answer, (list, tuple)):
                raise ValidationError("多选题正确答案需为选项标识列表")
            picked: list[str] = []
            for item in correct_answer:
                key = normalize_key(item)
                if key not in keys:
                    raise ValidationError("多选题正确答案必须来自选项")
                if key not in picked:
                    picked.append(key)
            if not picked:
                raise ValidationError("请至少选择 1 个正确答案")
            correct = sorted(picked)
    elif exercise_type == EXERCISE_TYPE_JUDGE:
        if not isinstance(correct_answer, str):
            raise ValidationError("判断题正确答案需为 true 或 false")
        value = correct_answer.strip().lower()
        if value not in JUDGE_VALUES:
            raise ValidationError("判断题正确答案需为 true 或 false")
        correct = value
    else:  # short answer
        if not isinstance(correct_answer, str) or not correct_answer.strip():
            raise ValidationError("简答题必须填写参考答案")
        correct = correct_answer.strip()
        if len(correct) > 2000:
            raise ValidationError("参考答案不能超过 2000 个字符")
        normalized_keywords = _normalize_keywords(keywords) or None

    return {
        "stem": normalized_stem,
        "options": normalized_options,
        "correct_answer": correct,
        "keywords": normalized_keywords,
        "analysis": normalized_analysis,
        "difficulty": normalized_difficulty,
    }


def resolve_mapping(
    course: Course, chapter_id: int | None, knowledge_id: int | None
) -> tuple[int | None, int | None]:
    if knowledge_id is not None and chapter_id is None:
        raise ValidationError("关联知识点前请先选择章节")
    if chapter_id is None:
        return None, None
    chapter: Chapter | None = next(
        (item for item in course.chapters if item.id == chapter_id), None
    )
    if chapter is None:
        raise ValidationError("章节不属于该课程")
    if knowledge_id is None:
        return chapter.id, None
    knowledge: Knowledge | None = next(
        (item for item in chapter.knowledges if item.id == knowledge_id), None
    )
    if knowledge is None:
        raise ValidationError("知识点不属于该章节")
    return chapter.id, knowledge.id


async def get_exercise(db: AsyncSession, exercise_id: int) -> Exercise:
    exercise = await db.scalar(
        select(Exercise)
        .options(*EXERCISE_LOAD)
        .where(Exercise.id == exercise_id, Exercise.is_deleted.is_(False))
    )
    if exercise is None:
        raise NotFoundError("习题不存在")
    return exercise


async def _reload_exercise(db: AsyncSession, exercise_id: int) -> Exercise:
    return await get_exercise(db, exercise_id)


async def get_answer_record(
    db: AsyncSession, exercise_id: int, student_id: int
) -> AnswerRecord | None:
    return await db.scalar(
        select(AnswerRecord).where(
            AnswerRecord.exercise_id == exercise_id,
            AnswerRecord.student_id == student_id,
        )
    )


async def create_exercise(
    db: AsyncSession, user: User, payload: dict[str, Any], *, ip: str | None = None
) -> Exercise:
    course = await course_service.get_accessible_course(
        db, user, int(payload["course_id"]), for_management=True
    )
    chapter_id, knowledge_id = resolve_mapping(
        course, payload.get("chapter_id"), payload.get("knowledge_id")
    )
    normalized = normalize_exercise_payload(
        exercise_type=payload.get("type"),
        stem=payload.get("stem"),
        options=payload.get("options"),
        correct_answer=payload.get("correct_answer"),
        keywords=payload.get("keywords"),
        analysis=payload.get("analysis"),
        difficulty=payload.get("difficulty", 3),
    )
    exercise = Exercise(
        course_id=course.id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
        created_by_id=user.id,
        type=payload["type"],
        stem=normalized["stem"],
        options_json=normalized["options"],
        correct_answer_json=normalized["correct_answer"],
        keywords_json=normalized["keywords"],
        analysis=normalized["analysis"],
        difficulty=normalized["difficulty"],
    )
    db.add(exercise)
    await db.flush()
    await record_audit(
        db,
        action=ACTION_EXERCISE_CREATE,
        actor=user,
        target_type="exercise",
        target_id=exercise.id,
        detail={"course_id": course.id, "type": exercise.type},
        ip=ip,
    )
    await db.commit()
    return await _reload_exercise(db, exercise.id)


async def update_exercise(
    db: AsyncSession,
    user: User,
    exercise_id: int,
    changes: dict[str, Any],
    *,
    ip: str | None = None,
) -> Exercise:
    exercise = await get_exercise(db, exercise_id)
    course = await course_service.get_course(db, exercise.course_id)
    course_service.ensure_manage_access(course, user)

    exercise_type = changes.get("type") if "type" in changes else exercise.type
    if exercise_type is None:
        exercise_type = exercise.type
    stem = changes["stem"] if "stem" in changes else exercise.stem
    options = changes["options"] if "options" in changes else exercise.options_json
    correct_answer = (
        changes["correct_answer"] if "correct_answer" in changes else exercise.correct_answer_json
    )
    keywords = changes["keywords"] if "keywords" in changes else exercise.keywords_json
    analysis = changes["analysis"] if "analysis" in changes else exercise.analysis
    difficulty = changes["difficulty"] if "difficulty" in changes else exercise.difficulty

    if "chapter_id" in changes or "knowledge_id" in changes:
        chapter_id = changes["chapter_id"] if "chapter_id" in changes else exercise.chapter_id
        knowledge_id = (
            changes["knowledge_id"] if "knowledge_id" in changes else exercise.knowledge_id
        )
        chapter_changed = "chapter_id" in changes and chapter_id != exercise.chapter_id
        if chapter_changed and "knowledge_id" not in changes:
            knowledge_id = None
        chapter_id, knowledge_id = resolve_mapping(course, chapter_id, knowledge_id)
    else:
        chapter_id, knowledge_id = exercise.chapter_id, exercise.knowledge_id

    normalized = normalize_exercise_payload(
        exercise_type=exercise_type,
        stem=stem,
        options=options,
        correct_answer=correct_answer,
        keywords=keywords,
        analysis=analysis,
        difficulty=difficulty,
    )

    exercise.type = exercise_type
    exercise.stem = normalized["stem"]
    exercise.options_json = normalized["options"]
    exercise.correct_answer_json = normalized["correct_answer"]
    exercise.keywords_json = normalized["keywords"]
    exercise.analysis = normalized["analysis"]
    exercise.difficulty = normalized["difficulty"]
    exercise.chapter_id = chapter_id
    exercise.knowledge_id = knowledge_id

    await record_audit(
        db,
        action=ACTION_EXERCISE_UPDATE,
        actor=user,
        target_type="exercise",
        target_id=exercise.id,
        detail={
            "course_id": exercise.course_id,
            "type": exercise.type,
            "fields": sorted(changes.keys()),
        },
        ip=ip,
    )
    await db.commit()
    return await _reload_exercise(db, exercise.id)


async def delete_exercise(
    db: AsyncSession, user: User, exercise_id: int, *, ip: str | None = None
) -> Exercise:
    exercise = await get_exercise(db, exercise_id)
    course = await course_service.get_course(db, exercise.course_id)
    course_service.ensure_manage_access(course, user)
    exercise.is_deleted = True
    await record_audit(
        db,
        action=ACTION_EXERCISE_DELETE,
        actor=user,
        target_type="exercise",
        target_id=exercise.id,
        detail={"course_id": exercise.course_id, "type": exercise.type},
        ip=ip,
    )
    await db.commit()
    return exercise


async def list_exercises(
    db: AsyncSession,
    user: User,
    *,
    course_id: int | None = None,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
    exercise_type: str | None = None,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Exercise], int]:
    conditions = [Exercise.is_deleted.is_(False)]
    base = select(Exercise).options(*EXERCISE_LOAD)
    count_stmt = select(func.count(func.distinct(Exercise.id))).select_from(Exercise)

    if user.role.name != ROLE_ADMIN:
        base = base.join(Course, Exercise.course_id == Course.id)
        count_stmt = count_stmt.join(Course, Exercise.course_id == Course.id)
        conditions.append(Course.teacher_id == user.id)

    if course_id is not None:
        conditions.append(Exercise.course_id == course_id)
    if chapter_id is not None:
        conditions.append(Exercise.chapter_id == chapter_id)
    if knowledge_id is not None:
        conditions.append(Exercise.knowledge_id == knowledge_id)
    if exercise_type:
        conditions.append(Exercise.type == exercise_type)
    if keyword and keyword.strip():
        conditions.append(Exercise.stem.like(f"%{keyword.strip()}%"))

    total = await db.scalar(count_stmt.where(*conditions))
    items = await db.scalars(
        base.where(*conditions)
        .order_by(Exercise.created_at.desc(), Exercise.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(items), int(total or 0)


def _student_scope_conditions(
    user: User,
    *,
    course_id: int | None = None,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
    exercise_type: str | None = None,
    keyword: str | None = None,
) -> list[Any]:
    conditions: list[Any] = [
        Exercise.is_deleted.is_(False),
        Course.status == COURSE_STATUS_APPROVED,
        CourseEnrollment.student_id == user.id,
    ]
    if course_id is not None:
        conditions.append(Exercise.course_id == course_id)
    if chapter_id is not None:
        conditions.append(Exercise.chapter_id == chapter_id)
    if knowledge_id is not None:
        conditions.append(Exercise.knowledge_id == knowledge_id)
    if exercise_type:
        conditions.append(Exercise.type == exercise_type)
    if keyword and keyword.strip():
        conditions.append(Exercise.stem.like(f"%{keyword.strip()}%"))
    return conditions


def _student_join(stmt: Any) -> Any:
    return stmt.join(Course, Exercise.course_id == Course.id).join(
        CourseEnrollment, CourseEnrollment.course_id == Course.id
    )


async def _practice_summary(
    db: AsyncSession, user: User, scope_conditions: list[Any]
) -> dict[str, int]:
    total = await db.scalar(
        _student_join(select(func.count(func.distinct(Exercise.id))).select_from(Exercise)).where(
            *scope_conditions
        )
    )
    answered_conditions = [AnswerRecord.student_id == user.id, *scope_conditions]
    answer_base = (
        select(func.count(AnswerRecord.id))
        .select_from(AnswerRecord)
        .join(Exercise, AnswerRecord.exercise_id == Exercise.id)
        .join(Course, Exercise.course_id == Course.id)
        .join(CourseEnrollment, CourseEnrollment.course_id == Course.id)
    )
    answered = await db.scalar(answer_base.where(*answered_conditions))
    correct = await db.scalar(
        answer_base.where(*answered_conditions, AnswerRecord.is_correct.is_(True))
    )
    answered_count = int(answered or 0)
    correct_count = int(correct or 0)
    return {
        "total": int(total or 0),
        "answered": answered_count,
        "correct": correct_count,
        "wrong": answered_count - correct_count,
    }


async def list_practice(
    db: AsyncSession,
    user: User,
    *,
    course_id: int | None = None,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
    exercise_type: str | None = None,
    keyword: str | None = None,
    only_wrong: bool = False,
    only_unanswered: bool = False,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[Exercise], int, dict[int, AnswerRecord], dict[str, int]]:
    scope_conditions = _student_scope_conditions(
        user,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
        exercise_type=exercise_type,
        keyword=keyword,
    )
    list_conditions = list(scope_conditions)
    answered_ids = select(AnswerRecord.exercise_id).where(AnswerRecord.student_id == user.id)
    if only_wrong:
        list_conditions.append(
            Exercise.id.in_(answered_ids.where(AnswerRecord.is_correct.is_(False)))
        )
    elif only_unanswered:
        list_conditions.append(~Exercise.id.in_(answered_ids))

    base = _student_join(select(Exercise).options(*EXERCISE_LOAD).select_from(Exercise))
    count_stmt = _student_join(select(func.count(func.distinct(Exercise.id))).select_from(Exercise))

    total = await db.scalar(count_stmt.where(*list_conditions))
    items = await db.scalars(
        base.where(*list_conditions)
        .order_by(Exercise.created_at.desc(), Exercise.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    item_list = list(items)

    records: dict[int, AnswerRecord] = {}
    ids = [item.id for item in item_list]
    if ids:
        rows = await db.scalars(
            select(AnswerRecord).where(
                AnswerRecord.student_id == user.id,
                AnswerRecord.exercise_id.in_(ids),
            )
        )
        records = {row.exercise_id: row for row in rows}

    summary = await _practice_summary(db, user, scope_conditions)
    return item_list, int(total or 0), records, summary


async def list_mistakes(
    db: AsyncSession,
    user: User,
    *,
    course_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[AnswerRecord], int, dict[str, int]]:
    conditions = [
        AnswerRecord.student_id == user.id,
        AnswerRecord.is_correct.is_(False),
        Exercise.is_deleted.is_(False),
    ]
    if course_id is not None:
        conditions.append(AnswerRecord.course_id == course_id)

    base = (
        select(AnswerRecord)
        .options(*ANSWER_LOAD)
        .join(Exercise, AnswerRecord.exercise_id == Exercise.id)
    )
    count_stmt = (
        select(func.count(AnswerRecord.id))
        .select_from(AnswerRecord)
        .join(Exercise, AnswerRecord.exercise_id == Exercise.id)
    )
    total = await db.scalar(count_stmt.where(*conditions))
    records = await db.scalars(
        base.where(*conditions)
        .order_by(AnswerRecord.created_at.desc(), AnswerRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scope_conditions = _student_scope_conditions(user, course_id=course_id)
    summary = await _practice_summary(db, user, scope_conditions)
    return list(records), int(total or 0), summary


async def submit_answer(
    db: AsyncSession,
    user: User,
    exercise_id: int,
    answer: Any,
    *,
    llm_client: LLMClient | None = None,
) -> tuple[Exercise, AnswerRecord, list[str] | None, dict[str, Any]]:
    exercise = await get_exercise(db, exercise_id)
    await course_service.get_accessible_course(db, user, exercise.course_id)

    existing = await db.scalar(
        select(AnswerRecord.id).where(
            AnswerRecord.exercise_id == exercise.id,
            AnswerRecord.student_id == user.id,
        )
    )
    if existing is not None:
        raise ConflictError("该题已作答，不能重复提交")

    result = grade_exercise(exercise, answer)
    grading_source = "exact"
    grading_feedback: str | None = None
    if exercise.type == EXERCISE_TYPE_SHORT:
        keywords = [str(item) for item in (exercise.keywords_json or []) if str(item).strip()]
        if keywords:
            grading_source = "keyword"
        else:
            grading_source = "similarity"
            if llm_client is not None:
                llm_result = await llm_client.grade_short_answer(
                    stem=exercise.stem,
                    reference_answer=str(exercise.correct_answer_json or ""),
                    student_answer=result["answer"],
                )
                if llm_result is not None:
                    result["score"] = max(0, min(100, int(llm_result["score"])))
                    result["is_correct"] = bool(llm_result["is_correct"])
                    grading_source = "llm"
                    grading_feedback = llm_result.get("feedback")

    record = AnswerRecord(
        exercise_id=exercise.id,
        student_id=user.id,
        course_id=exercise.course_id,
        answer_json=result["answer"],
        score=result["score"],
        is_correct=result["is_correct"],
    )
    db.add(record)
    now = utc_now()
    await mastery_service.record_event(
        db,
        student_id=user.id,
        event_type=EVENT_EXERCISE_ANSWER,
        course_id=exercise.course_id,
        exercise_id=exercise.id,
        knowledge_id=exercise.knowledge_id,
        dedup_key=f"exercise_answer:{exercise.id}",
        payload={
            "title": exercise.stem[:80],
            "score": result["score"],
            "is_correct": result["is_correct"],
            "type": exercise.type,
        },
    )
    await mastery_service.apply_exercise_answer(
        db,
        student_id=user.id,
        exercise=exercise,
        is_correct=result["is_correct"],
        now=now,
    )
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError("该题已作答，不能重复提交") from exc
    await db.refresh(record)
    grading_extra = {
        "grading_source": grading_source,
        "grading_feedback": grading_feedback,
    }
    return exercise, record, result["matched_keywords"], grading_extra


async def get_exercise_detail(db: AsyncSession, user: User, exercise_id: int) -> dict[str, Any]:
    from app.schemas.exercise import exercise_out

    exercise = await get_exercise(db, exercise_id)
    if user.role.name == ROLE_STUDENT:
        await course_service.get_accessible_course(db, user, exercise.course_id)
        record = await get_answer_record(db, exercise.id, user.id)
        return exercise_out(exercise, include_answer=record is not None, record=record)
    if "exercise:manage" not in {permission.code for permission in user.role.permissions}:
        raise ForbiddenError("无权访问该习题")
    course_service.ensure_manage_access(exercise.course, user)
    return exercise_out(exercise, include_answer=True)


async def list_practice_courses(db: AsyncSession, user: User) -> list[dict[str, Any]]:
    """Joined published courses with per-course practice statistics."""
    courses = (
        await db.scalars(
            select(Course)
            .options(*course_service.COURSE_LOAD)
            .join(CourseEnrollment, CourseEnrollment.course_id == Course.id)
            .where(
                CourseEnrollment.student_id == user.id,
                Course.status == COURSE_STATUS_APPROVED,
            )
            .order_by(Course.created_at.desc(), Course.id.desc())
        )
    ).all()
    ids = [course.id for course in courses]
    exercise_counts: dict[int, int] = {}
    answered_counts: dict[int, int] = {}
    correct_counts: dict[int, int] = {}
    if ids:
        for course_id, count in (
            await db.execute(
                select(Exercise.course_id, func.count(Exercise.id))
                .where(Exercise.course_id.in_(ids), Exercise.is_deleted.is_(False))
                .group_by(Exercise.course_id)
            )
        ).all():
            exercise_counts[course_id] = int(count)
        for course_id, answered, correct in (
            await db.execute(
                select(
                    AnswerRecord.course_id,
                    func.count(AnswerRecord.id),
                    func.sum(case((AnswerRecord.is_correct.is_(True), 1), else_=0)),
                )
                .join(Exercise, AnswerRecord.exercise_id == Exercise.id)
                .where(
                    AnswerRecord.student_id == user.id,
                    AnswerRecord.course_id.in_(ids),
                    Exercise.is_deleted.is_(False),
                )
                .group_by(AnswerRecord.course_id)
            )
        ).all():
            answered_counts[course_id] = int(answered or 0)
            correct_counts[course_id] = int(correct or 0)

    items: list[dict[str, Any]] = []
    for course in courses:
        answered = answered_counts.get(course.id, 0)
        correct = correct_counts.get(course.id, 0)
        items.append(
            {
                "course_id": course.id,
                "title": course.title,
                "description": course.description,
                "teacher": course.teacher.username if course.teacher else None,
                "chapter_count": len(course.chapters),
                "knowledge_count": sum(len(chapter.knowledges) for chapter in course.chapters),
                "exercise_total": exercise_counts.get(course.id, 0),
                "answered": answered,
                "correct": correct,
                "wrong": answered - correct,
            }
        )
    return items


async def list_exercise_courses(db: AsyncSession, user: User) -> list[dict[str, Any]]:
    """Teacher/admin course overview with exercise type breakdown."""
    stmt = select(Course).options(*course_service.COURSE_LOAD)
    if user.role.name != ROLE_ADMIN:
        stmt = stmt.where(Course.teacher_id == user.id)
    courses = (await db.scalars(stmt.order_by(Course.created_at.desc(), Course.id.desc()))).all()
    ids = [course.id for course in courses]
    type_counts: dict[int, dict[str, int]] = {course_id: {} for course_id in ids}
    totals: dict[int, int] = {course_id: 0 for course_id in ids}
    updated: dict[int, Any] = {}
    if ids:
        for course_id, exercise_type, count in (
            await db.execute(
                select(Exercise.course_id, Exercise.type, func.count(Exercise.id))
                .where(Exercise.course_id.in_(ids), Exercise.is_deleted.is_(False))
                .group_by(Exercise.course_id, Exercise.type)
            )
        ).all():
            type_counts[course_id][exercise_type] = int(count)
            totals[course_id] = totals.get(course_id, 0) + int(count)
        for course_id, last_updated in (
            await db.execute(
                select(Exercise.course_id, func.max(Exercise.updated_at))
                .where(Exercise.course_id.in_(ids), Exercise.is_deleted.is_(False))
                .group_by(Exercise.course_id)
            )
        ).all():
            updated[course_id] = last_updated

    items: list[dict[str, Any]] = []
    for course in courses:
        counts = type_counts.get(course.id, {})
        last_updated = updated.get(course.id)
        items.append(
            {
                "course_id": course.id,
                "title": course.title,
                "description": course.description,
                "status": course.status,
                "teacher": course.teacher.username if course.teacher else None,
                "chapter_count": len(course.chapters),
                "knowledge_count": sum(len(chapter.knowledges) for chapter in course.chapters),
                "exercise_total": totals.get(course.id, 0),
                "type_counts": {
                    "single": counts.get("single", 0),
                    "multiple": counts.get("multiple", 0),
                    "judge": counts.get("judge", 0),
                    "short": counts.get("short", 0),
                },
                "updated_at": last_updated.isoformat() if last_updated else None,
            }
        )
    return items


async def _existing_stems(db: AsyncSession, course_id: int) -> set[str]:
    rows = await db.scalars(
        select(Exercise.stem).where(Exercise.course_id == course_id, Exercise.is_deleted.is_(False))
    )
    return {str(stem).strip() for stem in rows}


def _validate_parsed_question(
    parsed: dict[str, Any],
) -> tuple[dict[str, Any] | None, list[str]]:
    errors = list(parsed.get("errors") or [])
    normalized: dict[str, Any] | None = None
    try:
        normalized = normalize_exercise_payload(
            exercise_type=parsed.get("type"),
            stem=parsed.get("stem"),
            options=parsed.get("options"),
            correct_answer=parsed.get("correct_answer"),
            keywords=parsed.get("keywords"),
            analysis=parsed.get("analysis"),
            difficulty=parsed.get("difficulty", 3),
        )
    except ValidationError as exc:
        if exc.message not in errors:
            errors.append(exc.message)
    return normalized, errors


def _preview_item(
    parsed: dict[str, Any],
    normalized: dict[str, Any] | None,
    errors: list[str],
    *,
    status: str,
) -> dict[str, Any]:
    return {
        "index": parsed["index"],
        "status": status,
        "type": parsed["type"],
        "stem": parsed["stem"],
        "options": (normalized["options"] if normalized and normalized["options"] else []),
        "correct_answer": (
            normalized["correct_answer"] if normalized else parsed.get("correct_answer")
        ),
        "keywords": (
            (normalized["keywords"] or []) if normalized else (parsed.get("keywords") or [])
        ),
        "keywords_auto": bool(
            status == "ok"
            and normalized
            and parsed["type"] == EXERCISE_TYPE_SHORT
            and not normalized["keywords"]
        ),
        "analysis": normalized["analysis"] if normalized else parsed.get("analysis"),
        "difficulty": normalized["difficulty"] if normalized else parsed.get("difficulty"),
        "errors": errors,
    }


async def preview_exercise_import(
    db: AsyncSession,
    user: User,
    *,
    filename: str | None,
    data: bytes,
    course_id: int,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
) -> dict[str, Any]:
    validate_docx_filename(filename)
    if len(data) > MAX_IMPORT_FILE_BYTES:
        raise ValidationError("Word 文档大小不能超过 5MB")
    course = await course_service.get_accessible_course(db, user, course_id, for_management=True)
    resolve_mapping(course, chapter_id, knowledge_id)
    parsed_items = parse_docx_questions(data)
    seen = await _existing_stems(db, course.id)

    preview_items: list[dict[str, Any]] = []
    summary = {"total": len(parsed_items), "ok": 0, "duplicate": 0, "error": 0}
    for parsed in parsed_items:
        normalized, errors = _validate_parsed_question(parsed)
        stem = (parsed.get("stem") or "").strip()
        if errors or normalized is None:
            status = "error"
            summary["error"] += 1
        elif stem in seen:
            status = "duplicate"
            errors.append("题库中已存在相同题干，导入时将跳过")
            summary["duplicate"] += 1
        else:
            status = "ok"
            summary["ok"] += 1
            seen.add(stem)
        preview_items.append(_preview_item(parsed, normalized, errors, status=status))

    return {
        "items": preview_items,
        "summary": summary,
        "llm_enabled": bool(get_settings().ollama_enabled),
    }


async def import_exercises(
    db: AsyncSession,
    user: User,
    *,
    filename: str | None,
    data: bytes,
    course_id: int,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
    llm_client: LLMClient | None = None,
    ip: str | None = None,
) -> dict[str, Any]:
    validate_docx_filename(filename)
    if len(data) > MAX_IMPORT_FILE_BYTES:
        raise ValidationError("Word 文档大小不能超过 5MB")
    course = await course_service.get_accessible_course(db, user, course_id, for_management=True)
    resolved_chapter, resolved_knowledge = resolve_mapping(course, chapter_id, knowledge_id)
    parsed_items = parse_docx_questions(data)
    seen = await _existing_stems(db, course.id)

    results: list[dict[str, Any]] = []
    imported = skipped = failed = llm_keywords = 0
    for parsed in parsed_items:
        normalized, errors = _validate_parsed_question(parsed)
        stem = (parsed.get("stem") or "").strip()
        base_item = {
            "index": parsed["index"],
            "type": parsed["type"],
            "stem": stem,
        }
        if errors or normalized is None:
            failed += 1
            results.append(
                {
                    **base_item,
                    "status": "failed",
                    "message": "；".join(errors) or "题目格式无法识别",
                }
            )
            continue
        if stem in seen:
            skipped += 1
            results.append(
                {
                    **base_item,
                    "status": "skipped",
                    "message": "题库中已存在相同题干，已跳过",
                }
            )
            continue

        keywords = normalized["keywords"] or []
        keywords_source: str | None = None
        if parsed["type"] == EXERCISE_TYPE_SHORT:
            if keywords:
                keywords_source = "document"
            else:
                if llm_client is not None:
                    suggested = await llm_client.suggest_keywords(
                        stem=normalized["stem"],
                        reference_answer=normalized["correct_answer"],
                    )
                    if suggested:
                        try:
                            keywords = _normalize_keywords(suggested[:5])
                        except ValidationError:
                            keywords = []
                        if keywords:
                            keywords_source = "llm"
                            llm_keywords += 1
                if not keywords:
                    keywords_source = "none"

        exercise = Exercise(
            course_id=course.id,
            chapter_id=resolved_chapter,
            knowledge_id=resolved_knowledge,
            created_by_id=user.id,
            type=parsed["type"],
            stem=normalized["stem"],
            options_json=normalized["options"],
            correct_answer_json=normalized["correct_answer"],
            keywords_json=keywords or None,
            analysis=normalized["analysis"],
            difficulty=normalized["difficulty"],
        )
        db.add(exercise)
        await db.flush()
        seen.add(stem)
        imported += 1
        results.append(
            {
                **base_item,
                "status": "imported",
                "id": exercise.id,
                "keywords_source": keywords_source,
                "keywords": keywords,
                "message": (
                    "已由本地模型提取关键词"
                    if keywords_source == "llm"
                    else (
                        "未提取关键词，作答时由本地模型或相似度判分"
                        if keywords_source == "none"
                        else None
                    )
                ),
            }
        )

    if imported:
        await record_audit(
            db,
            action=ACTION_EXERCISE_IMPORT,
            actor=user,
            target_type="exercise",
            target_id=None,
            detail={
                "course_id": course.id,
                "imported": imported,
                "skipped": skipped,
                "failed": failed,
                "llm_keywords": llm_keywords,
            },
            ip=ip,
        )
    await db.commit()
    return {
        "imported": imported,
        "skipped": skipped,
        "failed": failed,
        "llm_keywords": llm_keywords,
        "items": results,
    }
