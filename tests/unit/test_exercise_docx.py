"""Unit tests for Word (.docx) exercise parsing and template generation."""

from __future__ import annotations

import io

import pytest
from docx import Document

from app.core.errors import ValidationError
from app.services.exercise_docx import (
    MAX_IMPORT_FILE_BYTES,
    build_import_template,
    parse_docx_questions,
    validate_docx_filename,
)


def make_docx_bytes(*lines: str) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_parses_all_four_question_types():
    data = make_docx_bytes(
        "第一章 练习题",
        "1.（单选题）下列哪一项最符合监督学习的定义？",
        "A. 使用带标签的数据训练模型",
        "B. 对无标签数据进行聚类",
        "答案：A",
        "解析：监督学习依赖带标签的训练样本。",
        "难度：2",
        "2、以下哪些任务属于监督学习？",
        "A. 垃圾邮件分类",
        "B. 用户分群聚类",
        "C. 房价预测",
        "【答案】AC",
        "3. 深度优先遍历通常借助队列实现。",
        "答案：错误",
        "4. 简述交叉验证的作用。",
        "答案：将数据划分为多份，轮流验证并取平均结果。",
        "关键词：划分，平均，泛化",
    )

    items = parse_docx_questions(data)
    assert [item["type"] for item in items] == ["single", "multiple", "judge", "short"]
    assert all(item["errors"] == [] for item in items)

    single = items[0]
    assert single["stem"] == "下列哪一项最符合监督学习的定义？"
    assert single["options"] == [
        {"key": "A", "text": "使用带标签的数据训练模型"},
        {"key": "B", "text": "对无标签数据进行聚类"},
    ]
    assert single["correct_answer"] == "A"
    assert single["analysis"] == "监督学习依赖带标签的训练样本。"
    assert single["difficulty"] == 2

    multiple = items[1]
    assert multiple["correct_answer"] == ["A", "C"]
    assert multiple["difficulty"] == 3

    judge = items[2]
    assert judge["correct_answer"] == "false"
    assert judge["options"] is None

    short = items[3]
    assert short["correct_answer"] == "将数据划分为多份，轮流验证并取平均结果。"
    assert short["keywords"] == ["划分", "平均", "泛化"]


def test_short_answer_without_keywords_is_valid_and_multiline_reference():
    data = make_docx_bytes(
        "1. 简述监督学习的基本流程。",
        "答案：使用带标签数据训练模型",
        "并在验证集上评估效果",
        "解析：关注数据、训练和评估。",
    )

    items = parse_docx_questions(data)
    assert len(items) == 1
    short = items[0]
    assert short["type"] == "short"
    assert short["keywords"] is None
    assert short["errors"] == []
    assert short["correct_answer"] == "使用带标签数据训练模型\n并在验证集上评估效果"


@pytest.mark.parametrize(
    ("answer_line", "expected"),
    [
        ("答案：正确", "true"),
        ("答案：对", "true"),
        ("答案：√", "true"),
        ("答案：true", "true"),
        ("答案：错误", "false"),
        ("答案：错", "false"),
        ("答案：×", "false"),
        ("答案：false", "false"),
    ],
)
def test_judge_answer_aliases(answer_line, expected):
    data = make_docx_bytes("1.（判断题）这是一个判断。", answer_line)
    items = parse_docx_questions(data)
    assert items[0]["type"] == "judge"
    assert items[0]["correct_answer"] == expected
    assert items[0]["errors"] == []


def test_marker_only_line_starts_new_question():
    data = make_docx_bytes(
        "（多选题）",
        "以下哪些属于监督学习？",
        "A. 分类",
        "B. 聚类",
        "C. 回归",
        "答案：A、C",
    )
    items = parse_docx_questions(data)
    assert len(items) == 1
    assert items[0]["type"] == "multiple"
    assert items[0]["stem"] == "以下哪些属于监督学习？"
    assert items[0]["errors"] == []


def test_reports_structural_errors_per_question():
    data = make_docx_bytes(
        "1.（单选题）有两个答案的单选题",
        "A. 甲",
        "B. 乙",
        "答案：A、B",
        "2. 缺少答案的题目",
        "A. 甲",
        "B. 乙",
        "3. 只有一个选项的单选",
        "A. 甲",
        "答案：A",
        "4.（判断题）错误答案格式",
        "答案：也许吧",
        "5. 难度非法的题目",
        "答案：这是一道简答题",
        "难度：9",
    )
    items = parse_docx_questions(data)
    assert len(items) == 5
    assert any("只能包含一个选项" in error for error in items[0]["errors"])
    assert any("缺少答案" in error for error in items[1]["errors"])
    assert any("至少需要 2 个选项" in error for error in items[2]["errors"])
    assert any("判断题答案无法识别" in error for error in items[3]["errors"])
    assert any("难度需为 1-5" in error for error in items[4]["errors"])


def test_rejects_invalid_inputs():
    with pytest.raises(ValidationError):
        parse_docx_questions(b"")
    with pytest.raises(ValidationError):
        parse_docx_questions(b"not a real docx")
    with pytest.raises(ValidationError):
        parse_docx_questions(b"x" * (MAX_IMPORT_FILE_BYTES + 1))
    with pytest.raises(ValidationError):
        parse_docx_questions(make_docx_bytes("这里没有任何带编号的题目"))


def test_filename_validation():
    validate_docx_filename("题库.docx")
    for name in ("题库.doc", "题库.txt", "", None):
        with pytest.raises(ValidationError):
            validate_docx_filename(name)


def test_template_is_valid_docx_with_importable_examples():
    content = build_import_template()
    assert content.startswith(b"PK")
    items = parse_docx_questions(content)
    assert [item["type"] for item in items] == ["single", "multiple", "judge", "short"]
    assert all(item["errors"] == [] for item in items)
