"""Exercise bank management and student practice endpoints."""

from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.errors import ValidationError, success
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
from app.services.exercise_docx import MAX_IMPORT_FILE_BYTES, build_import_template
from app.services.llm_client import LLMClient, get_llm_client

router = APIRouter(prefix="/exercises", tags=["exercises"])

TYPE_PATTERN = f"^({'|'.join(sorted(EXERCISE_TYPES))})$"
DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def _read_import_upload(file: UploadFile) -> tuple[str, bytes]:
    filename = file.filename or ""
    data = await file.read(MAX_IMPORT_FILE_BYTES + 1)
    if len(data) > MAX_IMPORT_FILE_BYTES:
        raise ValidationError("Word 文档大小不能超过 5MB")
    return filename, data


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


@router.get("/practice/courses")
async def list_practice_courses(
    user: User = Depends(require_permission("exercise:answer")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items = await exercise_service.list_practice_courses(db, user)
    return success({"items": items})


@router.get("/courses")
async def list_exercise_courses(
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items = await exercise_service.list_exercise_courses(db, user)
    return success({"items": items})


@router.get("/import/template")
async def download_import_template(
    user: User = Depends(require_permission("exercise:manage")),
) -> Response:
    content = build_import_template()
    return Response(
        content=content,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="edumate_exercise_template.docx"'},
    )


@router.post("/import/preview")
async def preview_import(
    file: UploadFile = File(...),
    course_id: int = Form(...),
    chapter_id: int | None = Form(default=None),
    knowledge_id: int | None = Form(default=None),
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    filename, data = await _read_import_upload(file)
    result = await exercise_service.preview_exercise_import(
        db,
        user,
        filename=filename,
        data=data,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
    )
    return success(result)


@router.post("/import")
async def import_exercises(
    request: Request,
    file: UploadFile = File(...),
    course_id: int = Form(...),
    chapter_id: int | None = Form(default=None),
    knowledge_id: int | None = Form(default=None),
    user: User = Depends(require_permission("exercise:manage")),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
) -> dict:
    filename, data = await _read_import_upload(file)
    result = await exercise_service.import_exercises(
        db,
        user,
        filename=filename,
        data=data,
        course_id=course_id,
        chapter_id=chapter_id,
        knowledge_id=knowledge_id,
        llm_client=llm_client,
        ip=client_ip(request),
    )
    message = (
        f"已导入 {result['imported']} 道题（跳过 {result['skipped']}，失败 {result['failed']}）"
    )
    return success(result, message)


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
    llm_client: LLMClient = Depends(get_llm_client),
) -> dict:
    exercise, record, matched_keywords, grading_extra = await exercise_service.submit_answer(
        db, user, exercise_id, body.answer, llm_client=llm_client
    )
    return success(
        student_result_out(exercise, record, matched_keywords, grading_extra),
        "已提交作答",
    )
