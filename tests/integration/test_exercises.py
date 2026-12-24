"""Exercise bank CRUD, student practice, grading and mistake filtering."""

from __future__ import annotations

import pytest

API = "/api/v1"


async def auth_headers(client, username: str, password: str) -> dict[str, str]:
    response = await client.post(
        f"{API}/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


async def register_student(client, username: str) -> dict[str, str]:
    response = await client.post(
        f"{API}/auth/register",
        json={
            "username": username,
            "password": "StudentPass123!",
            "password_confirm": "StudentPass123!",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


async def create_teacher(client, admin_headers: dict[str, str], username: str) -> dict[str, str]:
    response = await client.post(
        f"{API}/admin/users",
        headers=admin_headers,
        json={
            "username": username,
            "password": "TeacherPass123!",
            "role": "teacher",
        },
    )
    assert response.status_code in (200, 201), response.text
    return await auth_headers(client, username, "TeacherPass123!")


async def build_course(
    client,
    *,
    teacher_headers: dict[str, str],
    admin_headers: dict[str, str],
    title: str,
    student_headers: dict[str, str] | None = None,
    approve: bool = True,
) -> dict:
    created = await client.post(
        f"{API}/courses",
        headers=teacher_headers,
        json={"title": title, "description": "习题测试课程"},
    )
    assert created.status_code == 201, created.text
    course_id = created.json()["data"]["id"]
    chapter = await client.post(
        f"{API}/courses/{course_id}/chapters",
        headers=teacher_headers,
        json={"title": "第一章 导论", "order_no": 0},
    )
    chapter_id = chapter.json()["data"]["id"]
    knowledge = await client.post(
        f"{API}/courses/{course_id}/chapters/{chapter_id}/knowledges",
        headers=teacher_headers,
        json={"name": "监督学习"},
    )
    knowledge_id = knowledge.json()["data"]["id"]
    info = {
        "course_id": course_id,
        "chapter_id": chapter_id,
        "knowledge_id": knowledge_id,
        "invite_code": None,
    }
    if approve:
        await client.post(f"{API}/courses/{course_id}/submit", headers=teacher_headers)
        approved = await client.post(
            f"{API}/courses/{course_id}/review",
            headers=admin_headers,
            json={"decision": "approve"},
        )
        assert approved.status_code == 200, approved.text
        info["invite_code"] = approved.json()["data"]["invite_code"]
        if student_headers is not None:
            joined = await client.post(
                f"{API}/courses/join",
                headers=student_headers,
                json={"invite_code": info["invite_code"]},
            )
            assert joined.status_code == 200, joined.text
    return info


async def create_teacher_context(client, seeded) -> dict:
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    student = await auth_headers(client, "student", seeded["password"])
    info = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=admin,
        title="习题课程",
        student_headers=student,
    )
    info.update({"teacher": teacher, "admin": admin, "student": student})
    return info


def single_payload(context: dict, **overrides) -> dict:
    payload = {
        "course_id": context["course_id"],
        "chapter_id": context["chapter_id"],
        "knowledge_id": context["knowledge_id"],
        "type": "single",
        "stem": "什么是监督学习？",
        "options": [
            {"key": "A", "text": "使用有标签数据训练"},
            {"key": "B", "text": "对无标签数据聚类"},
        ],
        "correct_answer": "A",
        "analysis": "监督学习使用带标签的数据训练模型。",
        "difficulty": 2,
    }
    payload.update(overrides)
    return payload


def multiple_payload(context: dict, **overrides) -> dict:
    payload = {
        "course_id": context["course_id"],
        "chapter_id": context["chapter_id"],
        "type": "multiple",
        "stem": "以下哪些属于监督学习任务？",
        "options": [
            {"key": "A", "text": "分类"},
            {"key": "B", "text": "聚类"},
            {"key": "C", "text": "回归"},
        ],
        "correct_answer": ["A", "C"],
        "analysis": "分类与回归属于监督学习，聚类属于无监督学习。",
        "difficulty": 3,
    }
    payload.update(overrides)
    return payload


def judge_payload(context: dict, **overrides) -> dict:
    payload = {
        "course_id": context["course_id"],
        "type": "judge",
        "stem": "聚类属于监督学习。",
        "correct_answer": "false",
        "analysis": "聚类属于无监督学习。",
        "difficulty": 1,
    }
    payload.update(overrides)
    return payload


def short_payload(context: dict, **overrides) -> dict:
    payload = {
        "course_id": context["course_id"],
        "chapter_id": context["chapter_id"],
        "knowledge_id": context["knowledge_id"],
        "type": "short",
        "stem": "简述监督学习的基本流程。",
        "correct_answer": "使用带标签数据训练模型并评估效果",
        "keywords": ["标签", "训练", "评估"],
        "analysis": "关注数据标签、模型训练与效果评估三个环节。",
        "difficulty": 4,
    }
    payload.update(overrides)
    return payload


async def create_exercises(client, context: dict) -> dict[str, dict]:
    created: dict[str, dict] = {}
    for key, builder in (
        ("single", single_payload),
        ("multiple", multiple_payload),
        ("judge", judge_payload),
        ("short", short_payload),
    ):
        response = await client.post(
            f"{API}/exercises", headers=context["teacher"], json=builder(context)
        )
        assert response.status_code == 201, response.text
        created[key] = response.json()["data"]
    return created


@pytest.mark.asyncio
async def test_teacher_manages_exercise_bank(client, seeded):
    context = await create_teacher_context(client, seeded)
    created = await create_exercises(client, context)

    assert created["single"]["correct_answer"] == "A"
    assert created["single"]["chapter_title"] == "第一章 导论"
    assert created["single"]["knowledge_title"] == "监督学习"
    assert created["multiple"]["correct_answer"] == ["A", "C"]
    assert created["short"]["keywords"] == ["标签", "训练", "评估"]
    assert created["judge"]["options"] == []

    listed = await client.get(f"{API}/exercises", headers=context["teacher"])
    assert listed.status_code == 200
    assert listed.json()["data"]["total"] == 4
    assert all("correct_answer" in item for item in listed.json()["data"]["items"])

    by_type = await client.get(
        f"{API}/exercises", headers=context["teacher"], params={"type": "multiple"}
    )
    assert by_type.json()["data"]["total"] == 1
    assert by_type.json()["data"]["items"][0]["type"] == "multiple"

    by_keyword = await client.get(
        f"{API}/exercises", headers=context["teacher"], params={"keyword": "聚类"}
    )
    assert [item["type"] for item in by_keyword.json()["data"]["items"]] == ["judge"]

    by_knowledge = await client.get(
        f"{API}/exercises",
        headers=context["teacher"],
        params={"knowledge_id": context["knowledge_id"]},
    )
    assert by_knowledge.json()["data"]["total"] == 2

    single_id = created["single"]["id"]
    updated = await client.put(
        f"{API}/exercises/{single_id}",
        headers=context["teacher"],
        json={"stem": "监督学习的核心特征是什么？", "difficulty": 4},
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()["data"]
    assert body["stem"] == "监督学习的核心特征是什么？"
    assert body["difficulty"] == 4
    assert body["correct_answer"] == "A"
    assert body["options"][0]["key"] == "A"

    cleared = await client.put(
        f"{API}/exercises/{single_id}",
        headers=context["teacher"],
        json={"chapter_id": None},
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["data"]["chapter_id"] is None
    assert cleared.json()["data"]["knowledge_id"] is None

    missing_chapter = await client.put(
        f"{API}/exercises/{single_id}",
        headers=context["teacher"],
        json={"knowledge_id": context["knowledge_id"]},
    )
    assert missing_chapter.status_code == 422

    remapped = await client.put(
        f"{API}/exercises/{single_id}",
        headers=context["teacher"],
        json={
            "chapter_id": context["chapter_id"],
            "knowledge_id": context["knowledge_id"],
        },
    )
    assert remapped.status_code == 200
    assert remapped.json()["data"]["chapter_id"] == context["chapter_id"]
    assert remapped.json()["data"]["knowledge_id"] == context["knowledge_id"]

    retyped = await client.put(
        f"{API}/exercises/{single_id}",
        headers=context["teacher"],
        json={"type": "judge", "correct_answer": "true"},
    )
    assert retyped.status_code == 200, retyped.text
    retyped_data = retyped.json()["data"]
    assert retyped_data["type"] == "judge"
    assert retyped_data["options"] == []
    assert retyped_data["correct_answer"] == "true"

    judge_id = created["judge"]["id"]
    deleted = await client.delete(f"{API}/exercises/{judge_id}", headers=context["teacher"])
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deleted"] is True

    after_delete = await client.get(f"{API}/exercises", headers=context["teacher"])
    assert after_delete.json()["data"]["total"] == 3
    gone = await client.get(f"{API}/exercises/{judge_id}", headers=context["teacher"])
    assert gone.status_code == 404
    again = await client.delete(f"{API}/exercises/{judge_id}", headers=context["teacher"])
    assert again.status_code == 404

    audits = await client.get(
        f"{API}/admin/audit-logs",
        headers=context["admin"],
        params={"target_type": "exercise", "page_size": 50},
    )
    actions = {item["action"] for item in audits.json()["data"]["items"]}
    assert {"exercise.create", "exercise.update", "exercise.delete"} <= actions


@pytest.mark.asyncio
async def test_exercise_validation_and_permissions(client, seeded):
    context = await create_teacher_context(client, seeded)
    teacher = context["teacher"]
    student = context["student"]

    invalid_payloads = [
        single_payload(context, options=None),
        single_payload(context, correct_answer="C"),
        single_payload(
            context,
            options=[
                {"key": "A", "text": "甲"},
                {"key": "A", "text": "乙"},
            ],
        ),
        single_payload(
            context,
            options=[
                {"key": "A1", "text": "甲"},
                {"key": "B", "text": "乙"},
            ],
        ),
        multiple_payload(context, correct_answer="A"),
        judge_payload(context, correct_answer="yes"),
        short_payload(context, keywords=[str(index) for index in range(21)]),
        single_payload(context, knowledge_id=context["knowledge_id"], chapter_id=None),
        single_payload(context, difficulty=6),
    ]
    for payload in invalid_payloads:
        response = await client.post(f"{API}/exercises", headers=teacher, json=payload)
        assert response.status_code == 422, (payload, response.text)

    referenced = await client.post(
        f"{API}/exercises", headers=teacher, json=single_payload(context)
    )
    assert referenced.status_code == 201
    exercise_id = referenced.json()["data"]["id"]

    other_course = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=context["admin"],
        title="另一门课程",
        approve=False,
    )
    foreign_chapter = await client.post(
        f"{API}/exercises",
        headers=teacher,
        json=single_payload(
            context, course_id=other_course["course_id"], chapter_id=context["chapter_id"]
        ),
    )
    assert foreign_chapter.status_code == 422
    foreign_knowledge = await client.post(
        f"{API}/exercises",
        headers=teacher,
        json=single_payload(
            context, course_id=other_course["course_id"], knowledge_id=context["knowledge_id"]
        ),
    )
    assert foreign_knowledge.status_code == 422

    # Students cannot manage the bank nor read management endpoints.
    assert (await client.get(f"{API}/exercises", headers=student)).status_code == 403
    assert (
        await client.post(f"{API}/exercises", headers=student, json=single_payload(context))
    ).status_code == 403
    assert (
        await client.put(
            f"{API}/exercises/{exercise_id}",
            headers=student,
            json={"stem": "学生越权修改"},
        )
    ).status_code == 403
    delete_as_student = await client.delete(f"{API}/exercises/{exercise_id}", headers=student)
    assert delete_as_student.status_code == 403

    # Teachers only manage their own courses.
    teacher2 = await create_teacher(client, context["admin"], "teacher2ex")
    own_list = await client.get(f"{API}/exercises", headers=teacher2)
    assert own_list.status_code == 200
    assert own_list.json()["data"]["total"] == 0
    assert (await client.get(f"{API}/exercises/{exercise_id}", headers=teacher2)).status_code == 403
    assert (
        await client.put(
            f"{API}/exercises/{exercise_id}", headers=teacher2, json={"stem": "越权修改"}
        )
    ).status_code == 403
    assert (
        await client.delete(f"{API}/exercises/{exercise_id}", headers=teacher2)
    ).status_code == 403
    assert (
        await client.post(
            f"{API}/exercises",
            headers=teacher2,
            json=single_payload(context),
        )
    ).status_code == 403

    # Teachers cannot use student answering endpoints.
    assert (await client.get(f"{API}/exercises/practice", headers=teacher)).status_code == 403
    assert (await client.get(f"{API}/exercises/mistakes", headers=teacher)).status_code == 403
    assert (
        await client.post(
            f"{API}/exercises/{exercise_id}/submit", headers=teacher, json={"answer": "A"}
        )
    ).status_code == 403

    # Registered but unenrolled students see nothing and cannot answer.
    outsider = await register_student(client, "exercise_outsider")
    practice = await client.get(f"{API}/exercises/practice", headers=outsider)
    assert practice.status_code == 200
    assert practice.json()["data"]["total"] == 0
    assert practice.json()["data"]["summary"] == {
        "total": 0,
        "answered": 0,
        "correct": 0,
        "wrong": 0,
    }
    assert (await client.get(f"{API}/exercises/{exercise_id}", headers=outsider)).status_code == 403
    assert (
        await client.post(
            f"{API}/exercises/{exercise_id}/submit", headers=outsider, json={"answer": "A"}
        )
    ).status_code == 403


@pytest.mark.asyncio
async def test_student_practice_hides_answers_until_submitted(client, seeded):
    context = await create_teacher_context(client, seeded)
    created = await create_exercises(client, context)
    student = context["student"]

    practice = await client.get(
        f"{API}/exercises/practice", headers=student, params={"course_id": context["course_id"]}
    )
    assert practice.status_code == 200, practice.text
    data = practice.json()["data"]
    assert data["total"] == 4
    assert data["summary"] == {"total": 4, "answered": 0, "correct": 0, "wrong": 0}
    for item in data["items"]:
        assert item["answered"] is False
        assert "correct_answer" not in item
        assert "keywords" not in item
        assert "analysis" not in item
    single_item = next(item for item in data["items"] if item["type"] == "single")
    assert [option["key"] for option in single_item["options"]] == ["A", "B"]

    detail = await client.get(f"{API}/exercises/{created['single']['id']}", headers=student)
    assert detail.status_code == 200
    assert "correct_answer" not in detail.json()["data"]

    invalid = await client.post(
        f"{API}/exercises/{created['single']['id']}/submit",
        headers=student,
        json={"answer": "C"},
    )
    assert invalid.status_code == 422

    submitted = await client.post(
        f"{API}/exercises/{created['single']['id']}/submit",
        headers=student,
        json={"answer": "B"},
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()["data"]
    assert result["my_answer"] == "B"
    assert result["my_score"] == 0
    assert result["is_correct"] is False
    assert result["correct_answer"] == "A"
    assert result["analysis"]
    assert result["answered"] is True

    duplicate = await client.post(
        f"{API}/exercises/{created['single']['id']}/submit",
        headers=student,
        json={"answer": "A"},
    )
    assert duplicate.status_code == 409

    answered_detail = await client.get(
        f"{API}/exercises/{created['single']['id']}", headers=student
    )
    assert answered_detail.json()["data"]["answered"] is True
    assert answered_detail.json()["data"]["correct_answer"] == "A"

    practice_after = await client.get(f"{API}/exercises/practice", headers=student)
    items = practice_after.json()["data"]["items"]
    single_after = next(item for item in items if item["id"] == created["single"]["id"])
    assert single_after["answered"] is True
    assert single_after["my_answer"] == "B"
    assert single_after["correct_answer"] == "A"
    for item in items:
        if item["id"] != created["single"]["id"]:
            assert "correct_answer" not in item
    assert practice_after.json()["data"]["summary"] == {
        "total": 4,
        "answered": 1,
        "correct": 0,
        "wrong": 1,
    }

    wrong_only = await client.get(
        f"{API}/exercises/practice", headers=student, params={"only_wrong": True}
    )
    assert [item["id"] for item in wrong_only.json()["data"]["items"]] == [created["single"]["id"]]

    unanswered = await client.get(
        f"{API}/exercises/practice", headers=student, params={"only_unanswered": True}
    )
    assert unanswered.json()["data"]["total"] == 3

    by_type = await client.get(
        f"{API}/exercises/practice", headers=student, params={"type": "judge"}
    )
    assert by_type.json()["data"]["total"] == 1

    by_keyword = await client.get(
        f"{API}/exercises/practice", headers=student, params={"keyword": "聚类"}
    )
    assert [item["type"] for item in by_keyword.json()["data"]["items"]] == ["judge"]


@pytest.mark.asyncio
async def test_submit_grading_and_mistakes(client, seeded):
    context = await create_teacher_context(client, seeded)
    created = await create_exercises(client, context)
    extra_short = await client.post(
        f"{API}/exercises",
        headers=context["teacher"],
        json=short_payload(
            context,
            stem="简述无监督学习的特点。",
            correct_answer="无标签数据聚类",
            keywords=["聚类", "无标签"],
        ),
    )
    assert extra_short.status_code == 201
    student = context["student"]

    partial = await client.post(
        f"{API}/exercises/{created['multiple']['id']}/submit",
        headers=student,
        json={"answer": ["A"]},
    )
    assert partial.status_code == 200, partial.text
    assert partial.json()["data"]["my_score"] == 50
    assert partial.json()["data"]["is_correct"] is False
    assert partial.json()["data"]["my_answer"] == ["A"]

    full = await client.post(
        f"{API}/exercises/{created['multiple']['id']}/submit",
        headers=student,
        json={"answer": ["C", "A"]},
    )
    assert full.status_code == 409

    judge = await client.post(
        f"{API}/exercises/{created['judge']['id']}/submit",
        headers=student,
        json={"answer": "false"},
    )
    assert judge.status_code == 200
    assert judge.json()["data"]["my_score"] == 100
    assert judge.json()["data"]["is_correct"] is True

    short_pass = await client.post(
        f"{API}/exercises/{created['short']['id']}/submit",
        headers=student,
        json={"answer": "用标签数据训练模型"},
    )
    assert short_pass.status_code == 200
    short_data = short_pass.json()["data"]
    assert short_data["my_score"] == 67
    assert short_data["is_correct"] is True
    assert short_data["matched_keywords"] == ["标签", "训练"]

    short_fail = await client.post(
        f"{API}/exercises/{extra_short.json()['data']['id']}/submit",
        headers=student,
        json={"answer": "只需要聚类"},
    )
    assert short_fail.status_code == 200
    fail_data = short_fail.json()["data"]
    assert fail_data["my_score"] == 50
    assert fail_data["is_correct"] is False
    assert fail_data["matched_keywords"] == ["聚类"]

    summary = await client.get(f"{API}/exercises/practice", headers=student)
    assert summary.json()["data"]["summary"] == {
        "total": 5,
        "answered": 4,
        "correct": 2,
        "wrong": 2,
    }

    mistakes = await client.get(f"{API}/exercises/mistakes", headers=student)
    assert mistakes.status_code == 200, mistakes.text
    data = mistakes.json()["data"]
    assert data["total"] == 2
    wrong_ids = {item["id"] for item in data["items"]}
    assert wrong_ids == {created["multiple"]["id"], extra_short.json()["data"]["id"]}
    for item in data["items"]:
        assert item["answered"] is True
        assert item["is_correct"] is False
        assert "correct_answer" in item
        assert "analysis" in item
        assert item["my_answer"] is not None
        assert item["my_score"] == 50

    filtered = await client.get(
        f"{API}/exercises/mistakes",
        headers=student,
        params={"course_id": context["course_id"]},
    )
    assert filtered.json()["data"]["total"] == 2
    other_course = await client.get(
        f"{API}/exercises/mistakes",
        headers=student,
        params={"course_id": 999999},
    )
    assert other_course.json()["data"]["total"] == 0


@pytest.mark.asyncio
async def test_practice_scope_soft_delete_and_failure_paths(client, seeded):
    context = await create_teacher_context(client, seeded)
    created = await create_exercises(client, context)
    teacher = context["teacher"]
    admin = context["admin"]
    student = context["student"]

    draft_course = await build_course(
        client,
        teacher_headers=teacher,
        admin_headers=admin,
        title="未发布课程",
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
    draft_id = draft_exercise.json()["data"]["id"]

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
    other_id = other_exercise.json()["data"]["id"]

    practice = await client.get(f"{API}/exercises/practice", headers=student)
    visible_ids = {item["id"] for item in practice.json()["data"]["items"]}
    assert visible_ids == {item["id"] for item in created.values()}
    assert practice.json()["data"]["total"] == 4

    for hidden_id, course_id in (
        (draft_id, draft_course["course_id"]),
        (other_id, other_course["course_id"]),
    ):
        filtered = await client.get(
            f"{API}/exercises/practice", headers=student, params={"course_id": course_id}
        )
        assert filtered.json()["data"]["total"] == 0
        assert (
            await client.get(f"{API}/exercises/{hidden_id}", headers=student)
        ).status_code == 403
        submit = await client.post(
            f"{API}/exercises/{hidden_id}/submit",
            headers=student,
            json={"answer": "A"},
        )
        assert submit.status_code == 403

    deleted_id = created["multiple"]["id"]
    assert (
        await client.delete(f"{API}/exercises/{deleted_id}", headers=teacher)
    ).status_code == 200
    after_delete = await client.get(f"{API}/exercises/practice", headers=student)
    assert after_delete.json()["data"]["total"] == 3
    assert deleted_id not in {item["id"] for item in after_delete.json()["data"]["items"]}
    assert (await client.get(f"{API}/exercises/{deleted_id}", headers=student)).status_code == 404
    assert (
        await client.post(
            f"{API}/exercises/{deleted_id}/submit",
            headers=student,
            json={"answer": ["A", "C"]},
        )
    ).status_code == 404

    wrong_type_answer = await client.post(
        f"{API}/exercises/{created['multiple']['id']}/submit",
        headers=student,
        json={"answer": "A"},
    )
    assert wrong_type_answer.status_code == 404

    # Submitting an invalid score once must not block a later valid attempt.
    retry = await client.post(
        f"{API}/exercises/{created['short']['id']}/submit",
        headers=student,
        json={"answer": ["标签"]},
    )
    assert retry.status_code == 422
    valid = await client.post(
        f"{API}/exercises/{created['short']['id']}/submit",
        headers=student,
        json={"answer": "标签、训练、评估"},
    )
    assert valid.status_code == 200
    assert valid.json()["data"]["my_score"] == 100
    assert valid.json()["data"]["is_correct"] is True


@pytest.mark.asyncio
async def test_short_answer_without_keywords_can_be_created_and_graded(client, seeded):
    context = await create_teacher_context(client, seeded)
    created = await client.post(
        f"{API}/exercises",
        headers=context["teacher"],
        json=short_payload(context, keywords=None),
    )
    assert created.status_code == 201, created.text
    data = created.json()["data"]
    assert data["keywords"] == []
    exercise_id = data["id"]

    # No LLM in tests: falls back to reference similarity.
    exact = await client.post(
        f"{API}/exercises/{exercise_id}/submit",
        headers=context["student"],
        json={"answer": "使用带标签数据训练模型并评估效果"},
    )
    assert exact.status_code == 200, exact.text
    exact_data = exact.json()["data"]
    assert exact_data["my_score"] == 100
    assert exact_data["is_correct"] is True
    assert exact_data["grading_source"] == "similarity"
    assert exact_data["matched_keywords"] == []

    # A second (unanswered) exercise receives a loosely related answer.
    second = await client.post(
        f"{API}/exercises",
        headers=context["teacher"],
        json=short_payload(context, stem="简述监督学习的评估方法。", keywords=None),
    )
    second_id = second.json()["data"]["id"]
    partial = await client.post(
        f"{API}/exercises/{second_id}/submit",
        headers=context["student"],
        json={"answer": "用带标签数据训练模型"},
    )
    assert partial.status_code == 200
    partial_data = partial.json()["data"]
    assert 0 <= partial_data["my_score"] <= 100
    assert partial_data["grading_source"] == "similarity"
    assert partial_data["is_correct"] == (partial_data["my_score"] >= 60)
