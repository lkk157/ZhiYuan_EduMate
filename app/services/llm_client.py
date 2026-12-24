"""Local Ollama LLM helper for short-answer assistance.

All calls are best-effort: network errors, timeouts or malformed responses
return ``None`` so exercise import and grading keep working without the model.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

MAX_KEYWORDS = 5
MAX_KEYWORD_LENGTH = 50

KEYWORD_SYSTEM_PROMPT = (
    "你是严谨的题库教研助手，只输出 JSON。"
    "任务：为简答题提取判分关键词，供自动判分使用。"
    f"要求：输出 2-{MAX_KEYWORDS} 个简短核心词或短语，每个不超过 {MAX_KEYWORD_LENGTH} 字，"
    "必须来自参考答案的关键信息点，不要输出整句。"
    '输出格式：{"keywords": ["关键词1", "关键词2"]}'
)

GRADE_SYSTEM_PROMPT = (
    "你是严谨的阅卷老师，只输出 JSON。"
    "任务：根据题干、参考答案和学生的回答打分。"
    "评分标准：覆盖参考答案核心要点得 100 分；覆盖大部分要点得 60-99 分；"
    "只覆盖少量要点得 1-59 分；答非所问或空白得 0 分。"
    "60 分及以上视为回答正确。"
    '输出格式：{"score": 整数, "is_correct": true/false, "reason": "不超过 60 字的评分理由"}'
)


def _load_json(raw: str) -> Any:
    text = (raw or "").strip()
    if not text:
        return None
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for pattern in (r"\{.*\}", r"\[.*\]"):
        match = re.search(pattern, text, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                continue
    return None


def _normalize_keyword(value: Any) -> str:
    word = str(value or "").strip().strip("\"'“”‘’").strip()
    word = re.sub(r"^\d+[.、)）\s]+", "", word)
    word = word.strip("，,。.；;：:")
    if not word or len(word) > MAX_KEYWORD_LENGTH:
        return ""
    return word


def parse_keywords(raw: str) -> list[str] | None:
    data = _load_json(raw)
    candidates: list[Any] = []
    if isinstance(data, list):
        candidates = data
    elif isinstance(data, dict):
        preferred = data.get("keywords") or data.get("关键词") or data.get("关键词数组")
        if isinstance(preferred, list):
            candidates = preferred
        elif isinstance(preferred, str):
            candidates = re.split(r"[,，、;；]+", preferred)
        else:
            for value in data.values():
                if isinstance(value, list):
                    candidates = value
                    break
                if isinstance(value, str):
                    candidates = re.split(r"[,，、;；]+", value)
                    break
    if not candidates and raw:
        candidates = re.split(r"[,，、;；\n]+", raw.strip().strip("[]{}"))
    keywords: list[str] = []
    for item in candidates:
        if isinstance(item, dict):
            item = item.get("keyword") or item.get("word") or item.get("text") or ""
        word = _normalize_keyword(item)
        if word and word not in keywords:
            keywords.append(word)
    return keywords[:MAX_KEYWORDS] or None


def _to_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "是", "正确", "对"}:
            return True
        if normalized in {"false", "0", "no", "否", "错误", "错"}:
            return False
    return None


def parse_grade(raw: str) -> dict[str, Any] | None:
    data = _load_json(raw)
    if not isinstance(data, dict):
        return None
    score_raw: Any = None
    for key in ("score", "得分", "分数"):
        if key in data:
            score_raw = data[key]
            break
    correct_raw: Any = None
    for key in ("is_correct", "correct", "正确", "是否正确"):
        if key in data:
            correct_raw = data[key]
            break
    reason_raw: Any = ""
    for key in ("reason", "feedback", "理由", "评价", "反馈"):
        if key in data:
            reason_raw = data[key]
            break

    score: int | None = None
    if score_raw is not None:
        if isinstance(score_raw, str):
            match = re.search(r"-?\d+", score_raw)
            score_raw = match.group(0) if match else None
        try:
            score = int(float(score_raw))
        except (TypeError, ValueError):
            score = None
    is_correct = _to_bool(correct_raw)
    if score is None and is_correct is None:
        return None
    if score is None:
        score = 100 if is_correct else 0
    score = max(0, min(100, score))
    if is_correct is None:
        is_correct = score >= 60
    reason = str(reason_raw or "").strip()
    if len(reason) > 200:
        reason = reason[:200]
    return {"score": score, "is_correct": is_correct, "feedback": reason or None}


class LLMClient:
    """Thin async client for the local Ollama chat endpoint."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
        enabled: bool | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout = float(timeout or settings.ollama_timeout_seconds)
        self.enabled = settings.ollama_enabled if enabled is None else enabled

    async def chat(self, prompt: str, *, system: str | None = None) -> str | None:
        if not self.enabled:
            return None
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_ctx": 4096},
        }
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.post("/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
            content = ((data.get("message") or {}).get("content") or "").strip()
            return content or None
        except Exception:  # noqa: BLE001 - model assistance must never break business flows
            logger.warning("Ollama call failed; continuing without LLM assistance", exc_info=True)
            return None

    async def suggest_keywords(self, *, stem: str, reference_answer: str) -> list[str] | None:
        prompt = f"题干：{stem}\n参考答案：{reference_answer}\n请提取判分关键词并按指定 JSON 输出。"
        raw = await self.chat(prompt, system=KEYWORD_SYSTEM_PROMPT)
        if not raw:
            return None
        return parse_keywords(raw)

    async def grade_short_answer(
        self, *, stem: str, reference_answer: str, student_answer: str
    ) -> dict[str, Any] | None:
        prompt = (
            f"题干：{stem}\n参考答案：{reference_answer}\n学生回答：{student_answer}\n"
            "请判分并按指定 JSON 输出。"
        )
        raw = await self.chat(prompt, system=GRADE_SYSTEM_PROMPT)
        if not raw:
            return None
        return parse_grade(raw)


_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


def reset_llm_client() -> None:
    global _llm_client
    _llm_client = None
