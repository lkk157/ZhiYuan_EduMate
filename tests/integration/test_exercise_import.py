"""Word import, LLM-assisted grading and course overview endpoints."""

from __future__ import annotations

import io

import pytest
from docx import Document

from app.main import app
from app.services.exercise_docx import parse_docx_questions
from app.services.llm_client import get_llm_client
from tests.integration.test_exercises import (
    API,
    auth_headers,
    build_course,
    create_exercises,
    create_teacher_context,
    single_payload,
)

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def make_docx_bytes(*lines: str) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class FakeLLM:
    def __init__(self) -> None:
        self.keywords: list[str] | None = ["标签", "训练", "评估"]
        self.grade: dict | None = {
            "score": 82,
            "is_correct": True,
            "feedback": "要点基本覆盖",
        }
        self.suggest_calls: list[dict] = []
        self.grade_calls: list[dict] = []

    async def suggest_keywords(self, *, stem: str, reference_answer: str):
        self.suggest_calls.append({"stem": stem, "reference_answer": reference_answer})
        return list(self.keywords) if self.keywords is not None else None

    async def grade_short_answer(self, *, stem: str, reference_answer: str, student_answer: str):
        self.grade_calls.append(
            {
                "stem": stem,
                "reference_answer": reference_answer,
                "student_answer": student_answer,
            }
        )
        return dict(self.grade) if self.grade is not None else None


@pytest.fixture
def fake_llm():
    llm = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: llm
    yield llm
    app.dependency_overrides.pop(get_llm_client, None)


async def post_multipart(client, url: str, headers: dict, *, filename: str, data: bytes, **fields):
    form = {key: str(value) for key, value in fields.items() if value is not None}
    return await client.post(
        url,
        headers=headers,
        data=form,
        files={"file": (filename, data, DOCX_MIME)},
    )


def mixed_import_docx() -> bytes:
    return make_docx_bytes(
        "第一章 导入测试题",
        "1.（单选题）下列哪项是监督学习？",
        "A. 使用带标签数据训练",
        "B. 对无标签数据聚类",
        "答案：A",
        "解析：监督学习使用标签。",
        "2. 以下哪些属于监督学习任务？",
        "A. 分类",
        "B. 聚类",
        "C. 回归",
        "答案：AC",
        "3.（判断题）聚类属于监督学习。",
        "答案：错误",
        "4. 简述交叉验证的作用与基本做法。",
        "答案：将数据划分为多份，轮流验证并取平均结果，用于评估泛化能力。",
        "5. 简述过拟合的含义。",
        "答案：模型在训练集表现好、测试集表现差。",
        "关键词：训练误差，测试误差",
        "6. 已存在的题目",
        "A. 选项甲",
        "B. 选项乙",
        "答案：A",
        "7.（单选题）答案不唯一的题目",
        "A. 甲",
        "B. 乙",
        "答案：A、B",
    )


@pytest.mark.asyncio
async def test_preview_and_import_docx_with_llm_keywords(client, seeded, fake_llm):
    context = await create_teacher_context(client, seeded)
    teacher = context["teacher"]
    course_id = context["course_id"]

    existing = await client.post(
        f"{API}/exercises",
        headers=teacher,
        json=single_payload(context, stem="已存在的题目", chapter_id=None, knowledge_id=None),
    )
    assert existing.status_code == 201, existing.text

    docx_bytes = mixed_import_docx()
    preview = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher,
        filename="题库.docx",
        data=docx_bytes,
        course_id=course_id,
        chapter_id=context["chapter_id"],
        knowledge_id=context["knowledge_id"],
    )
    assert preview.status_code == 200, preview.text
    preview_data = preview.json()["data"]
    assert preview_data["summary"] == {"total": 7, "ok": 5, "duplicate": 1, "error": 1}
    statuses = [item["status"] for item in preview_data["items"]]
    assert statuses == ["ok", "ok", "ok", "ok", "ok", "duplicate", "error"]
    assert preview_data["items"][3]["keywords_auto"] is True
    assert preview_data["items"][4]["keywords_auto"] is False
    assert preview_data["items"][4]["keywords"] == ["训练误差", "测试误差"]
    assert preview_data["items"][5]["errors"]
    assert preview_data["items"][6]["errors"]

    still_only_one = await client.get(f"{API}/exercises", headers=teacher)
    assert still_only_one.json()["data"]["total"] == 1
    assert fake_llm.suggest_calls == []

    imported = await post_multipart(
        client,
        f"{API}/exercises/import",
        teacher,
        filename="题库.docx",
        data=docx_bytes,
        course_id=course_id,
        chapter_id=context["chapter_id"],
        knowledge_id=context["knowledge_id"],
    )
    assert imported.status_code == 200, imported.text
    result = imported.json()["data"]
    assert result["imported"] == 5
    assert result["skipped"] == 1
    assert result["failed"] == 1
    assert result["llm_keywords"] == 1
    assert len(fake_llm.suggest_calls) == 1
    assert "交叉验证" in fake_llm.suggest_calls[0]["stem"]

    imported_items = [item for item in result["items"] if item["status"] == "imported"]
    short_with_llm = next(item for item in imported_items if "交叉验证" in item["stem"])
    assert short_with_llm["keywords_source"] == "llm"
    assert short_with_llm["keywords"] == ["标签", "训练", "评估"]
    short_with_doc = next(item for item in imported_items if "过拟合" in item["stem"])
    assert short_with_doc["keywords_source"] == "document"
    assert short_with_doc["keywords"] == ["训练误差", "测试误差"]

    listed = await client.get(f"{API}/exercises", headers=teacher, params={"page_size": 50})
    assert listed.json()["data"]["total"] == 6
    by_stem = {item["stem"]: item for item in listed.json()["data"]["items"]}
    stored_short = by_stem["简述交叉验证的作用与基本做法。"]
    assert stored_short["keywords"] == ["标签", "训练", "评估"]
    assert stored_short["chapter_id"] == context["chapter_id"]
    assert stored_short["knowledge_id"] == context["knowledge_id"]

    again = await post_multipart(
        client,
        f"{API}/exercises/import",
        teacher,
        filename="题库.docx",
        data=docx_bytes,
        course_id=course_id,
    )
    assert again.status_code == 200
    again_data = again.json()["data"]
    assert again_data["imported"] == 0
    assert again_data["skipped"] == 6
    assert again_data["failed"] == 1

    audits = await client.get(
        f"{API}/admin/audit-logs",
        headers=context["admin"],
        params={"target_type": "exercise", "action": "exercise.import", "page_size": 20},
    )
    assert audits.json()["data"]["total"] >= 1
    detail = audits.json()["data"]["items"][0]["detail"]
    assert detail["imported"] == 5
    assert detail["llm_keywords"] == 1


@pytest.mark.asyncio
async def test_short_answer_import_without_llm_and_semantic_grading(client, seeded, fake_llm):
    context = await create_teacher_context(client, seeded)
    teacher = context["teacher"]
    student = context["student"]
    fake_llm.keywords = None

    docx_bytes = make_docx_bytes(
        "1. 简述监督学习的基本流程。",
        "答案：使用带标签数据训练模型并评估效果。",
        "2. 简述无监督学习的特点。",
        "答案：对无标签数据进行聚类分析。",
    )
    imported = await post_multipart(
        client,
        f"{API}/exercises/import",
        teacher,
        filename="简答题.docx",
        data=docx_bytes,
        course_id=context["course_id"],
    )
    assert imported.status_code == 200, imported.text
    data = imported.json()["data"]
    assert data["imported"] == 2
    assert data["llm_keywords"] == 0
    assert all(item["keywords_source"] == "none" for item in data["items"])
    imported_ids = [item["id"] for item in data["items"]]

    listed = await client.get(f"{API}/exercises", headers=teacher, params={"page_size": 50})
    imported_questions = [
        item for item in listed.json()["data"]["items"] if item["type"] == "short"
    ]
    assert len(imported_questions) == 2
    assert all(item["keywords"] == [] for item in imported_questions)

    # First submission: LLM semantic grading succeeds.
    first_submit = await client.post(
        f"{API}/exercises/{imported_ids[0]}/submit",
        headers=student,
        json={"answer": "用有标签的数据训练模型，再在测试集上评估效果"},
    )
    assert first_submit.status_code == 200, first_submit.text
    first_data = first_submit.json()["data"]
    assert first_data["my_score"] == 82
    assert first_data["is_correct"] is True
    assert first_data["grading_source"] == "llm"
    assert first_data["grading_feedback"] == "要点基本覆盖"
    assert first_data["correct_answer"] == "使用带标签数据训练模型并评估效果。"
    assert len(fake_llm.grade_calls) == 1
    assert fake_llm.grade_calls[0]["student_answer"].startswith("用有标签")

    # Second submission: LLM unavailable, similarity fallback still grades.
    fake_llm.grade = None
    second_submit = await client.post(
        f"{API}/exercises/{imported_ids[1]}/submit",
        headers=student,
        json={"answer": "对无标签数据进行聚类分析"},
    )
    assert second_submit.status_code == 200, second_submit.text
    second_data = second_submit.json()["data"]
    assert second_data["grading_source"] == "similarity"
    assert second_data["my_score"] == 100
    assert second_data["is_correct"] is True
    assert second_data["grading_feedback"] is None


@pytest.mark.asyncio
async def test_import_validation_permissions_and_template(client, seeded):
    context = await create_teacher_context(client, seeded)
    teacher = context["teacher"]
    student = context["student"]

    txt_preview = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher,
        filename="题库.txt",
        data=b"1. hello",
        course_id=context["course_id"],
    )
    assert txt_preview.status_code == 422

    doc_preview = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher,
        filename="题库.doc",
        data=b"legacy",
        course_id=context["course_id"],
    )
    assert doc_preview.status_code == 422

    corrupt = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher,
        filename="坏文件.docx",
        data=b"not a docx",
        course_id=context["course_id"],
    )
    assert corrupt.status_code == 422

    empty_doc = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher,
        filename="空.docx",
        data=make_docx_bytes("这里没有题目"),
        course_id=context["course_id"],
    )
    assert empty_doc.status_code == 422

    for url in (f"{API}/exercises/import/preview", f"{API}/exercises/import"):
        denied = await post_multipart(
            client,
            url,
            student,
            filename="题库.docx",
            data=make_docx_bytes("1. 题干", "答案：A"),
            course_id=context["course_id"],
        )
        assert denied.status_code == 403
    assert (
        await client.get(f"{API}/exercises/import/template", headers=student)
    ).status_code == 403

    teacher2 = await client.post(
        f"{API}/admin/users",
        headers=context["admin"],
        json={"username": "teacher2imp", "password": "TeacherPass123!", "role": "teacher"},
    )
    assert teacher2.status_code in (200, 201)
    teacher2_headers = await auth_headers(client, "teacher2imp", "TeacherPass123!")
    foreign = await post_multipart(
        client,
        f"{API}/exercises/import/preview",
        teacher2_headers,
        filename="题库.docx",
        data=make_docx_bytes("1. 题干", "答案：A"),
        course_id=context["course_id"],
    )
    assert foreign.status_code == 403

    template = await client.get(f"{API}/exercises/import/template", headers=teacher)
    assert template.status_code == 200
    assert template.headers["content-type"].startswith(DOCX_MIME)
    assert "attachment" in template.headers["content-disposition"]
    assert template.content.startswith(b"PK")
    parsed = parse_docx_questions(template.content)
    assert [item["type"] for item in parsed] == ["single", "multiple", "judge", "short"]
    assert all(item["errors"] == [] for item in parsed)


@pytest.mark.asyncio
async def test_course_overview_endpoints(client, seeded):
    context = await create_teacher_context(client, seeded)
    teacher = context["teacher"]
    admin = context["admin"]
    student = context["student"]
    created = await create_exercises(client, context)
    single_id = created["single"]["id"]

    draft_course = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=admin,
        title="草稿课程",
        approve=False,
    )
    draft_exercise = await client.post(
        f"{API}/exercises",
        headers=teacher,
        json=single_payload(
            context,
            course_id=draft_course["course_id"],
            chapter_id=None,
            knowledge_id=None,
        ),
    )
    assert draft_exercise.status_code == 201

    other_course = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=admin,
        title="未加入课程",
        approve=True,
    )
    other_exercise = await client.post(
        f"{API}/exercises",
        headers=teacher,
        json=single_payload(
            context,
            course_id=other_course["course_id"],
            chapter_id=None,
            knowledge_id=None,
        ),
    )
    assert other_exercise.status_code == 201

    empty_course = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=admin,
        title="空题库课程",
        approve=False,
    )

    # Teacher course overview: own courses, all statuses, with type counts.
    teacher_overview = await client.get(f"{API}/exercises/courses", headers=teacher)
    assert teacher_overview.status_code == 200
    items = {item["course_id"]: item for item in teacher_overview.json()["data"]["items"]}
    assert set(items) == {
        context["course_id"],
        draft_course["course_id"],
        other_course["course_id"],
        empty_course["course_id"],
    }
    main_course = items[context["course_id"]]
    assert main_course["exercise_total"] == 4
    assert main_course["type_counts"] == {
        "single": 1,
        "multiple": 1,
        "judge": 1,
        "short": 1,
    }
    assert main_course["updated_at"] is not None
    assert items[draft_course["course_id"]]["status"] == "draft"
    assert items[draft_course["course_id"]]["exercise_total"] == 1
    empty_item = items[empty_course["course_id"]]
    assert empty_item["exercise_total"] == 0
    assert empty_item["type_counts"] == {"single": 0, "multiple": 0, "judge": 0, "short": 0}
    assert empty_item["updated_at"] is None

    # Other teacher does not see these courses.
    teacher2 = await client.post(
        f"{API}/admin/users",
        headers=admin,
        json={"username": "teacher2ov", "password": "TeacherPass123!", "role": "teacher"},
    )
    assert teacher2.status_code in (200, 201)
    teacher2_headers = await auth_headers(client, "teacher2ov", "TeacherPass123!")
    own_only = await client.get(f"{API}/exercises/courses", headers=teacher2_headers)
    assert own_only.json()["data"]["items"] == []

    # Admin sees every course.
    admin_overview = await client.get(f"{API}/exercises/courses", headers=admin)
    assert len(admin_overview.json()["data"]["items"]) == 4

    # Student overview only lists joined, published courses with live stats.
    practice_courses = await client.get(f"{API}/exercises/practice/courses", headers=student)
    assert practice_courses.status_code == 200
    student_items = practice_courses.json()["data"]["items"]
    assert [item["course_id"] for item in student_items] == [context["course_id"]]
    course_stats = student_items[0]
    assert course_stats["title"] == "习题课程"
    assert course_stats["teacher"] == "teacher"
    assert course_stats["exercise_total"] == 4
    assert course_stats["answered"] == 0
    assert course_stats["correct"] == 0
    assert course_stats["wrong"] == 0

    submitted = await client.post(
        f"{API}/exercises/{single_id}/submit",
        headers=student,
        json={"answer": "A"},
    )
    assert submitted.status_code == 200
    practice_courses_after = await client.get(f"{API}/exercises/practice/courses", headers=student)
    updated = practice_courses_after.json()["data"]["items"][0]
    assert updated["answered"] == 1
    assert updated["correct"] == 1
    assert updated["wrong"] == 0

    outsider = await client.post(
        f"{API}/auth/register",
        json={
            "username": "overview_outsider",
            "password": "StudentPass123!",
            "password_confirm": "StudentPass123!",
        },
    )
    assert outsider.status_code == 201
    outsider_headers = {"Authorization": f"Bearer {outsider.json()['data']['access_token']}"}
    empty = await client.get(f"{API}/exercises/practice/courses", headers=outsider_headers)
    assert empty.json()["data"]["items"] == []

    # Cross-role access is blocked.
    assert (await client.get(f"{API}/exercises/courses", headers=student)).status_code == 403
    assert (
        await client.get(f"{API}/exercises/practice/courses", headers=teacher)
    ).status_code == 403
