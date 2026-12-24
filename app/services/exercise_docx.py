"""Parse and generate .docx files for the exercise bank import feature."""

from __future__ import annotations

import io
import re
from typing import Any

from docx import Document

from app.core.errors import ValidationError

MAX_IMPORT_FILE_BYTES = 5 * 1024 * 1024
MAX_IMPORT_QUESTIONS = 200

QUESTION_START = re.compile(
    r"^(?:第\s*(\d+)\s*题\s*[.、．:：]?\s*|[（(]?\s*(\d+)\s*[.、．)）]\s*)(.*)$"
)
TYPE_MARKER = re.compile(r"^[（(\[【]\s*(单选|多选|判断|简答|选择)题?\s*[）)\]】]\s*")
TYPE_MARKER_ONLY = re.compile(r"^[（(\[【]\s*(单选|多选|判断|简答|选择)题?\s*[）)\]】]$")
OPTION_RE = re.compile(r"^([A-Ha-h])\s*[.、．:：)）]\s*(.+)$")
ANSWER_RE = re.compile(r"^(?:【答案】|\[答案\]|正确答案|参考答案|答案)\s*[:：]?\s*(.*)$")
ANALYSIS_RE = re.compile(r"^(?:【解析】|\[解析\]|答案解析|解析|解答|分析)\s*[:：]?\s*(.*)$")
KEYWORDS_RE = re.compile(r"^(?:【关键词】|\[关键词\]|判分关键词|关键词|采分点)\s*[:：]?\s*(.*)$")
DIFFICULTY_RE = re.compile(r"^(?:【难度】|\[难度\]|难度)\s*[:：]?\s*(.*)$")

TYPE_MARKER_MAP = {
    "单选": "single",
    "多选": "multiple",
    "判断": "judge",
    "简答": "short",
    "选择": "choice",
}

JUDGE_ALIASES = {
    "true": "true",
    "t": "true",
    "正确": "true",
    "对": "true",
    "√": "true",
    "✔": "true",
    "是": "true",
    "1": "true",
    "false": "false",
    "f": "false",
    "错误": "false",
    "错": "false",
    "×": "false",
    "✗": "false",
    "x": "false",
    "否": "false",
    "0": "false",
}

TEMPLATE_EXAMPLE_LINES = [
    "以下 4 道示例题展示了推荐的书写格式，老师可按同样格式继续添加题目；"
    "题型标记可以省略，系统会根据选项与答案自动判断。",
    "",
    "1.（单选题）下列哪一项最符合监督学习的定义？",
    "A. 使用带标签的数据训练模型",
    "B. 对无标签数据进行聚类",
    "C. 通过奖励信号训练智能体",
    "答案：A",
    "解析：监督学习依赖带标签的训练样本学习输入到输出的映射。",
    "难度：2",
    "",
    "2. 以下哪些任务属于监督学习？",
    "A. 垃圾邮件分类",
    "B. 用户分群聚类",
    "C. 房价预测",
    "答案：A、C",
    "解析：分类与回归属于监督学习，聚类属于无监督学习。",
    "",
    "3.（判断题）深度优先遍历通常借助队列实现。",
    "答案：错误",
    "解析：深度优先遍历通常借助栈或递归实现。",
    "",
    "4.（简答题）简述交叉验证的作用与基本做法。",
    "答案：将数据划分为多份，轮流用其中一份验证、其余训练，最终取平均结果，"
    "用于更稳定地评估模型泛化能力。",
    "解析：交叉验证通过多次划分与平均降低单次划分带来的评估波动。",
    "关键词：划分，平均，泛化",
    "",
    "说明：",
    "• 每题以编号开头（如 1. / 1、/ (1) / 第1题），选项以 A. B. C. 开头。",
    "• 答案行支持“答案：A”“【答案】A”；多选题答案写作 A、C 或 AC。",
    "• 简答题可写“关键词：”行；不写也能导入，系统会在导入时尝试用本地模型自动提取关键词，"
    "作答时按参考答案与语义判分。",
    "• 解析、难度为可选项；题干重复的题目会自动跳过。",
    "• 仅支持 .docx 格式，单文件不超过 5MB，单次最多 200 道题。",
]


def validate_docx_filename(filename: str | None) -> None:
    name = (filename or "").strip().lower()
    if name.endswith(".docx"):
        return
    if name.endswith(".doc"):
        raise ValidationError("仅支持 .docx 格式的 Word 文档，请将旧版 .doc 另存为 .docx 后重试")
    raise ValidationError("仅支持 .docx 格式的 Word 文档")


def _new_block(index: int, rest: str) -> dict[str, Any]:
    declared, text = _strip_marker(rest)
    return {
        "index": index,
        "declared_type": declared,
        "stem": text,
        "options": [],
        "answer_raw": None,
        "keywords": [],
        "analysis": None,
        "difficulty": None,
        "errors": [],
    }


def _strip_marker(text: str) -> tuple[str | None, str]:
    match = TYPE_MARKER.match(text)
    if match:
        return TYPE_MARKER_MAP.get(match.group(1)), text[match.end() :].strip()
    return None, text


def _split_keywords(text: str) -> list[str]:
    return [item.strip() for item in re.split(r"[,，、;；]+", text or "") if item.strip()]


def _extract_choice_letters(raw: str) -> list[str]:
    letters: list[str] = []
    for letter in re.findall(r"[A-Ha-h]", raw or ""):
        upper = letter.upper()
        if upper not in letters:
            letters.append(upper)
    return letters


def _normalize_judge(raw: str) -> str | None:
    value = (raw or "").strip().splitlines()[0].strip() if (raw or "").strip() else ""
    value = value.strip("。.！!；;，, ")
    return JUDGE_ALIASES.get(value.lower(), JUDGE_ALIASES.get(value))


def _parse_lines(lines: list[str]) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    last_field = "stem"

    for raw_line in lines:
        line = (raw_line or "").replace("\u3000", " ").strip()
        if not line:
            continue

        start = QUESTION_START.match(line)
        if start:
            rest = (start.group(3) or "").strip()
            current = _new_block(len(blocks) + 1, rest)
            blocks.append(current)
            last_field = "stem"
            continue

        marker_only = TYPE_MARKER_ONLY.match(line)
        if marker_only:
            declared = TYPE_MARKER_MAP.get(marker_only.group(1))
            if current is not None and not current["stem"] and current["answer_raw"] is None:
                current["declared_type"] = declared
                continue
            current = _new_block(len(blocks) + 1, "")
            current["declared_type"] = declared
            blocks.append(current)
            last_field = "stem"
            continue

        if current is None:
            continue

        answer = ANSWER_RE.match(line)
        if answer:
            current["answer_raw"] = answer.group(1).strip()
            last_field = "answer"
            continue

        analysis = ANALYSIS_RE.match(line)
        if analysis:
            chunk = analysis.group(1).strip()
            existing = current["analysis"] or ""
            if existing and chunk:
                current["analysis"] = f"{existing}\n{chunk}"
            elif chunk:
                current["analysis"] = chunk
            last_field = "analysis"
            continue

        keywords = KEYWORDS_RE.match(line)
        if keywords:
            current["keywords"].extend(_split_keywords(keywords.group(1)))
            last_field = "keywords"
            continue

        difficulty = DIFFICULTY_RE.match(line)
        if difficulty:
            raw_level = difficulty.group(1).strip()
            if raw_level:
                try:
                    value = int(re.search(r"-?\d+", raw_level).group(0))
                except (AttributeError, TypeError, ValueError):
                    value = -1
                if 1 <= value <= 5:
                    current["difficulty"] = value
                else:
                    current["errors"].append("难度需为 1-5 的整数")
            last_field = "difficulty"
            continue

        if current["answer_raw"] is None and not current["analysis"]:
            option = OPTION_RE.match(line)
            if option:
                key = option.group(1).upper()
                if any(item["key"] == key for item in current["options"]):
                    current["errors"].append(f"选项 {key} 重复")
                else:
                    current["options"].append({"key": key, "text": option.group(2).strip()})
                last_field = f"option:{len(current['options']) - 1}"
                continue

        if last_field == "stem":
            current["stem"] = f"{current['stem']}\n{line}" if current["stem"] else line
        elif last_field == "answer":
            current["answer_raw"] = f"{current['answer_raw']}\n{line}"
        elif last_field == "analysis":
            current["analysis"] = f"{current['analysis']}\n{line}" if current["analysis"] else line
        elif last_field == "keywords":
            current["keywords"].extend(_split_keywords(line))
        elif last_field.startswith("option:"):
            idx = int(last_field.split(":", 1)[1])
            if 0 <= idx < len(current["options"]):
                current["options"][idx]["text"] = f"{current['options'][idx]['text']}\n{line}"
    return blocks


def _finalize_block(block: dict[str, Any]) -> dict[str, Any]:
    errors = list(block["errors"])
    stem = (block["stem"] or "").strip()
    answer_raw = (block["answer_raw"] or "").strip()
    options = block["options"]
    declared = block["declared_type"]
    letters = _extract_choice_letters(answer_raw)

    if not stem:
        errors.append("缺少题干")
    if not answer_raw:
        errors.append("缺少答案（请添加“答案：”行）")

    options_out: list[dict[str, str]] | None = None
    keywords_out: list[str] | None = None
    correct_answer: Any = None

    if declared in ("single", "multiple", "judge", "short"):
        qtype = declared
    elif declared == "choice":
        qtype = "multiple" if len(letters) >= 2 else "single"
    elif options:
        qtype = "multiple" if len(letters) >= 2 else "single"
    elif answer_raw and _normalize_judge(answer_raw) is not None:
        qtype = "judge"
    else:
        qtype = "short"

    if qtype == "single":
        if len(options) < 2:
            errors.append("单选题至少需要 2 个选项")
        else:
            options_out = options
        if not letters:
            errors.append("单选题答案无法识别选项标识")
        elif len(letters) > 1:
            errors.append("单选题答案只能包含一个选项标识")
        else:
            correct_answer = letters[0]
    elif qtype == "multiple":
        if len(options) < 2:
            errors.append("多选题至少需要 2 个选项")
        else:
            options_out = options
        if not letters:
            errors.append("多选题答案无法识别选项标识")
        else:
            correct_answer = sorted(letters)
    elif qtype == "judge":
        value = _normalize_judge(answer_raw)
        if value is None:
            errors.append("判断题答案无法识别，请填写“正确/错误”或 true/false")
        correct_answer = value or "true"
    else:
        correct_answer = answer_raw
        keywords_out = [item for item in block["keywords"] if item] or None
        if not keywords_out:
            keywords_out = None

    difficulty = block["difficulty"] if block["difficulty"] is not None else 3
    analysis = (block["analysis"] or "").strip() or None
    return {
        "index": block["index"],
        "type": qtype,
        "stem": stem,
        "options": options_out,
        "correct_answer": correct_answer,
        "keywords": keywords_out,
        "analysis": analysis,
        "difficulty": difficulty,
        "errors": errors,
    }


def parse_docx_questions(data: bytes) -> list[dict[str, Any]]:
    """Parse a .docx byte stream into normalized exercise candidates."""
    if not data:
        raise ValidationError("上传的文件为空")
    if len(data) > MAX_IMPORT_FILE_BYTES:
        raise ValidationError("Word 文档大小不能超过 5MB")
    try:
        document = Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001 - python-docx raises several error types
        raise ValidationError("无法解析 Word 文档，请确认文件为有效的 .docx 格式") from exc

    lines = [paragraph.text for paragraph in document.paragraphs]
    blocks = _parse_lines(lines)
    if not blocks and document.tables:
        table_lines: list[str] = []
        for table in document.tables:
            for row in table.rows:
                seen_cells: set[int] = set()
                for cell in row.cells:
                    if id(cell._tc) in seen_cells:
                        continue
                    seen_cells.add(id(cell._tc))
                    table_lines.extend(paragraph.text for paragraph in cell.paragraphs)
        blocks = _parse_lines(table_lines)

    if not blocks:
        raise ValidationError("未识别到题目，请按模板为每道题编号（如 1.）并添加“答案：”行")
    if len(blocks) > MAX_IMPORT_QUESTIONS:
        raise ValidationError(f"单次最多导入 {MAX_IMPORT_QUESTIONS} 道题")
    return [_finalize_block(block) for block in blocks]


def build_import_template() -> bytes:
    """Generate the downloadable .docx import template."""
    document = Document()
    document.add_heading("EduMate 题库导入模板", level=1)
    for line in TEMPLATE_EXAMPLE_LINES:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
