"""Recommendation feedback request schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RecommendFeedbackRequest(BaseModel):
    material_id: int = Field(ge=1)
    action: Literal["click", "like", "dislike"]
    request_id: str | None = Field(default=None, max_length=64)
