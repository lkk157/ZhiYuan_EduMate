"""Knowledge mastery overview for students."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.errors import success
from app.db.models.rbac import ROLE_STUDENT, User
from app.db.session import get_db
from app.services import mastery_service

router = APIRouter(prefix="/mastery", tags=["mastery"])


@router.get("")
async def get_mastery(
    course_id: int | None = Query(default=None, ge=1),
    user: User = Depends(require_role(ROLE_STUDENT)),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return success(await mastery_service.mastery_overview(db, user, course_id=course_id))
