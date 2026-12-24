"""Learning event serializers."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.db.models.mastery import (
    EVENT_EXERCISE_ANSWER,
    EVENT_LABELS,
    EVENT_MATERIAL_COMPLETE,
    EVENT_MATERIAL_DOWNLOAD,
    EVENT_MATERIAL_VIEW,
    EVENT_QA_ASK,
    LearningEvent,
)


def _iso(value: Any) -> Any:
    return value.isoformat() if isinstance(value, datetime) else value


def _event_summary(event: LearningEvent) -> str:
    payload = event.payload_json or {}
    title = str(payload.get("title") or payload.get("question") or "").strip()
    if event.event_type == EVENT_MATERIAL_VIEW:
        return f"浏览资料「{title}」" if title else "浏览学习资料"
    if event.event_type == EVENT_MATERIAL_DOWNLOAD:
        return f"下载资料「{title}」" if title else "下载学习资料"
    if event.event_type == EVENT_MATERIAL_COMPLETE:
        return f"完成资料「{title}」" if title else "完成学习资料"
    if event.event_type == EVENT_EXERCISE_ANSWER:
        score = payload.get("score")
        if title and score is not None:
            return f"作答习题「{title}」，得分 {score}"
        if title:
            return f"作答习题「{title}」"
        return "完成一道习题"
    if event.event_type == EVENT_QA_ASK:
        return f"向 AI 学伴提问「{title}」" if title else "向 AI 学伴提问"
    return str(event.event_type)


def learning_event_out(event: LearningEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "event_type": event.event_type,
        "label": EVENT_LABELS.get(event.event_type, event.event_type),
        "summary": _event_summary(event),
        "course_id": event.course_id,
        "material_id": event.material_id,
        "exercise_id": event.exercise_id,
        "knowledge_id": event.knowledge_id,
        "knowledge_base_id": event.knowledge_base_id,
        "payload": event.payload_json or {},
        "created_at": _iso(event.created_at),
    }
