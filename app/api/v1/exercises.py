"""Exercise bank management and student practice endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.errors import success
from app.db.models.exercise import EXERCISE_TYPES
from app.db.models.rbac import User
from app.db.session import get_db
from app.schemas.exercise import (
    ExerciseCreateRequest,
    ExerciseSubmitRequest,
    ExerciseUpdateRequest,
    exercise_out,
    student_result_out,
)
from app.services import exercise_service
from app.services.audit_service import client_ip

router = APIRouter(prefix="/exercises", tags=["exercises"])

TYPE_PATTERN = f"^({'|'.join(sorted(EXERCISE_TYPES))})$"


@router.get("")
async def list_exercises(
    course_id: int | None = Query(default=None, ge=1),
    chapter_id: int | None = Query(default=None, ge=1),
    knowledge_id: int | None = Query(default=None, ge=1),
    type: str | None = Query(default=None, pattern=TYPE_PATTERN),
    keyword: str | None = Query(default=None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items, total = await exercise_service.list_exercises(
        db,
        user,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
        exercise_type=type,
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return success(
        {
            "items": [exercise_out(item, include_answer=True) for item in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_exercise(
    body: ExerciseCreateRequest,
    request: Request,
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    exercise = await exercise_service.create_exercise(
        db, user, body.model_dump(), ip=client_ip(request)
    )
    return success(exercise_out(exercise, include_answer=True), "习题创建成功")


@router.get("/practice")
async def list_practice(
    course_id: int | None = Query(default=None, ge=1),
    chapter_id: int | None = Query(default=None, ge=1),
    knowledge_id: int | None = Query(default=None, ge=1),
    type: str | None = Query(default=None, pattern=TYPE_PATTERN),
    keyword: str | None = Query(default=None, max_length=100),
    only_wrong: bool = Query(default=False),
    only_unanswered: bool = Query(default=False),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    user: User = Depends(require_permission("exercise:answer")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items, total, records, summary = await exercise_service.list_practice(
        db,
        user,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
        exercise_type=type,
        keyword=keyword,
        only_wrong=only_wrong,
        only_unanswered=only_unanswered,
        page=page,
        page_size=page_size,
    )
    return success(
        {
            "items": [
                exercise_out(
                    item,
                    include_answer=records.get(item.id) is not None,
                    record=records.get(item.id),
                )
                for item in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
            "summary": summary,
        }
    )


@router.get("/mistakes")
async def list_mistakes(
    course_id: int | None = Query(default=None, ge=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    user: User = Depends(require_permission("exercise:answer")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    records, total, summary = await exercise_service.list_mistakes(
        db, user, course_id=course_id, page=page, page_size=page_size
    )
    return success(
        {
            "items": [
                exercise_out(
                    record.exercise,
                    include_answer=True,
                    record=record,
                )
                for record in records
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
            "summary": summary,
        }
    )


@router.get("/{exercise_id}")
async def get_exercise(
    exercise_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    payload = await exercise_service.get_exercise_detail(db, user, exercise_id)
    return success(payload)


@router.put("/{exercise_id}")
async def update_exercise(
    exercise_id: int,
    body: ExerciseUpdateRequest,
    request: Request,
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    exercise = await exercise_service.update_exercise(
        db,
        user,
        exercise_id,
        body.model_dump(exclude_unset=True),
        ip=client_ip(request),
    )
    return success(exercise_out(exercise, include_answer=True), "习题已更新")


@router.delete("/{exercise_id}")
async def delete_exercise(
    exercise_id: int,
    request: Request,
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await exercise_service.delete_exercise(db, user, exercise_id, ip=client_ip(request))
    return success({"deleted": True, "exercise_id": exercise_id}, "习题已删除")


@router.post("/{exercise_id}/submit")
async def submit_exercise(
    exercise_id: int,
    body: ExerciseSubmitRequest,
    user: User = Depends(require_permission("exercise:answer")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    exercise, record, matched_keywords = await exercise_service.submit_answer(
        db, user, exercise_id, body.answer
    )
    return success(student_result_out(exercise, record, matched_keywords), "已提交作答")
