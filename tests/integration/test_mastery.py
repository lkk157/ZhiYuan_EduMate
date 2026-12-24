"""Learning behaviour ingestion, cold-start mastery and student mastery views."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.models.course import Course
from app.db.models.mastery import KnowledgeMastery, LearningEvent
from app.db.models.material import Material, MaterialView
from app.main import app
from app.services.mastery_service import bkt_update, study_boost
from app.services.rag_client import get_rag_client


class FakeAskRag:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def ask(self, question: str, *, group_ids=None, guide_mode: bool = False):
        self.calls.append({"question": question, "group_ids": group_ids})
        return {
            "answer": "监督学习使用带标签的数据训练模型。",
            "sources": [],
            "hit": True,
            "intent": "qa",
            "scope_note": None,
        }

    async def health(self) -> dict:
        return {"status": "ok"}


@pytest.fixture
def fake_rag() -> FakeAskRag:
    return FakeAskRag()


@pytest.fixture(autouse=True)
def override_rag(fake_rag):
    app.dependency_overrides[get_rag_client] = lambda: fake_rag
    yield
    app.dependency_overrides.pop(get_rag_client, None)


async def auth_headers(client, username: str, password: str) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


async def register_student(client, username: str) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "password": "StudentPass123!",
            "password_confirm": "StudentPass123!",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}


async def build_course(
    client,
    teacher,
    admin,
    *,
    title: str = "掌握度测试课程",
    knowledges: tuple[str, ...] = ("监督学习", "模型评估"),
) -> dict:
    created = await client.post(
        "/api/v1/courses",
        headers=teacher,
        json={"title": title, "description": "行为采集与掌握度测试课程"},
    )
    assert created.status_code == 201, created.text
    course_id = created.json()["data"]["id"]
    chapter = await client.post(
        f"/api/v1/courses/{course_id}/chapters",
        headers=teacher,
        json={"title": "第一章 基础", "order_no": 0},
    )
    assert chapter.status_code == 201, chapter.text
    chapter_id = chapter.json()["data"]["id"]
    knowledge_ids = []
    for name in knowledges:
        knowledge = await client.post(
            f"/api/v1/courses/{course_id}/chapters/{chapter_id}/knowledges",
            headers=teacher,
            json={"name": name, "difficulty": 2},
        )
        assert knowledge.status_code == 201, knowledge.text
        knowledge_ids.append(knowledge.json()["data"]["id"])
    await client.post(f"/api/v1/courses/{course_id}/submit", headers=teacher)
    reviewed = await client.post(
        f"/api/v1/courses/{course_id}/review",
        headers=admin,
        json={"decision": "approve"},
    )
    assert reviewed.status_code == 200, reviewed.text
    return {
        "course": reviewed.json()["data"],
        "course_id": course_id,
        "chapter_id": chapter_id,
        "knowledge_ids": knowledge_ids,
    }


async def setup_context(client, seeded) -> dict:
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    student = await auth_headers(client, "student", seeded["password"])
    context = await build_course(client, teacher, admin)
    joined = await client.post(
        "/api/v1/courses/join",
        headers=student,
        json={"invite_code": context["course"]["invite_code"]},
    )
    assert joined.status_code == 200, joined.text
    return {"teacher": teacher, "admin": admin, "student": student, **context}


async def seed_material(
    session_factory,
    *,
    course_id: int,
    uploader_id: int,
    chapter_id: int | None,
    knowledge_id: int | None,
    title: str = "监督学习讲义",
    relative_path: str = "mastery/lecture.pdf",
) -> int:
    absolute = get_settings().upload_path / relative_path
    absolute.parent.mkdir(parents=True, exist_ok=True)
    absolute.write_bytes(b"%PDF-1.4 mastery test content")
    async with session_factory() as session:
        material = Material(
            scope="course",
            course_id=course_id,
            chapter_id=chapter_id,
            knowledge_id=knowledge_id,
            uploader_id=uploader_id,
            title=title,
            source_filename=Path(relative_path).name,
            rag_filename=f"m0__{Path(relative_path).name}",
            file_path=relative_path,
            file_type=".pdf",
            file_size=absolute.stat().st_size,
            status="approved",
            index_status="indexed",
            vector_doc_id="9001",
        )
        session.add(material)
        await session.commit()
        return material.id


def find_knowledge(data: dict, knowledge_id: int) -> dict:
    for course in data["courses"]:
        for chapter in course["chapters"]:
            for item in chapter["knowledges"]:
                if item["knowledge_id"] == knowledge_id:
                    return item
    raise AssertionError(f"knowledge {knowledge_id} not found")


async def test_mastery_cold_start_defaults_and_permissions(client, seeded):
    context = await setup_context(client, seeded)
    student = context["student"]
    teacher = context["teacher"]

    response = await client.get("/api/v1/mastery", headers=student)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["summary"] == {
        "course_count": 1,
        "knowledge_count": 2,
        "observed_count": 0,
        "unobserved_count": 2,
        "weak_count": 0,
        "average_mastery": 0.25,
        "prior": 0.25,
        "weak_threshold": 0.4,
        "strong_threshold": 0.7,
    }
    assert data["recent_events"] == []
    course = data["courses"][0]
    assert course["course_id"] == context["course_id"]
    assert course["average_mastery"] == 0.25
    assert course["observed_count"] == 0
    assert course["weak_count"] == 0
    items = course["chapters"][0]["knowledges"]
    assert [item["name"] for item in items] == ["监督学习", "模型评估"]
    for item in items:
        assert item["mastery"] == 0.25
        assert item["percent"] == 25
        assert item["observed"] is False
        assert item["level"] == "unobserved"
        assert item["level_label"] == "未评估"
        assert item["attempt_count"] == 0
        assert item["study_count"] == 0

    filtered = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=student
    )
    assert filtered.status_code == 200
    assert filtered.json()["data"]["summary"]["knowledge_count"] == 2

    forbidden = await client.get("/api/v1/mastery", headers=teacher)
    assert forbidden.status_code == 403

    other = await register_student(client, "mastery_outsider_cold")
    empty = await client.get("/api/v1/mastery", headers=other)
    assert empty.status_code == 200
    empty_data = empty.json()["data"]
    assert empty_data["courses"] == []
    assert empty_data["summary"]["average_mastery"] is None
    assert empty_data["summary"]["unobserved_count"] == 0
    assert empty_data["recent_events"] == []

    unjoined_filter = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=other
    )
    assert unjoined_filter.status_code == 403
    missing = await client.get("/api/v1/mastery?course_id=99999", headers=other)
    assert missing.status_code == 404


async def test_exercise_answers_update_events_and_mastery(client, seeded, session_factory):
    context = await setup_context(client, seeded)
    teacher, student = context["teacher"], context["student"]
    k1, k2 = context["knowledge_ids"]
    student_id = seeded["users"]["student"]["id"]

    async def create_exercise(payload: dict) -> int:
        response = await client.post("/api/v1/exercises", headers=teacher, json=payload)
        assert response.status_code == 201, response.text
        return response.json()["data"]["id"]

    async def submit(exercise_id: int, answer: str) -> None:
        response = await client.post(
            f"/api/v1/exercises/{exercise_id}/submit",
            headers=student,
            json={"answer": answer},
        )
        assert response.status_code == 200, response.text

    q1 = await create_exercise(
        {
            "course_id": context["course_id"],
            "chapter_id": context["chapter_id"],
            "knowledge_id": k1,
            "type": "single",
            "stem": "监督学习依赖哪类数据训练模型？",
            "options": [
                {"key": "A", "text": "带标签数据"},
                {"key": "B", "text": "无标签数据"},
            ],
            "correct_answer": "A",
        }
    )
    await submit(q1, "A")
    expected_first = round(bkt_update(0.25, True), 4)

    overview = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=student
    )
    data = overview.json()["data"]
    item = find_knowledge(data, k1)
    assert item["observed"] is True
    assert item["mastery"] == expected_first
    assert item["percent"] == round(expected_first * 100)
    assert item["attempt_count"] == 1
    assert item["correct_count"] == 1
    assert item["level"] == "medium"
    assert item["level_label"] == "巩固中"
    assert item["last_event_type"] == "exercise_answer"
    assert data["recent_events"][0]["event_type"] == "exercise_answer"
    assert data["recent_events"][0]["label"] == "习题作答"
    assert data["recent_events"][0]["payload"]["score"] == 100
    assert find_knowledge(data, k2)["observed"] is False

    home = await client.get("/api/v1/home/overview", headers=student)
    stats = home.json()["data"]["stats"]
    assert stats["observed_knowledge_count"] == 1
    assert stats["weak_knowledge_count"] == 0
    assert stats["knowledge_count"] == 2
    assert stats["average_mastery"] == round((expected_first + 0.25) / 2, 4)

    q2 = await create_exercise(
        {
            "course_id": context["course_id"],
            "chapter_id": context["chapter_id"],
            "knowledge_id": k1,
            "type": "judge",
            "stem": "监督学习不需要标签即可训练。",
            "correct_answer": "false",
        }
    )
    await submit(q2, "true")
    expected_second = round(bkt_update(expected_first, False), 4)
    assert expected_second < expected_first
    overview = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=student
    )
    item = find_knowledge(overview.json()["data"], k1)
    assert item["mastery"] == expected_second
    assert item["attempt_count"] == 2
    assert item["correct_count"] == 1

    duplicate = await client.post(
        f"/api/v1/exercises/{q2}/submit",
        headers=student,
        json={"answer": "false"},
    )
    assert duplicate.status_code == 409

    q3 = await create_exercise(
        {
            "course_id": context["course_id"],
            "type": "judge",
            "stem": "这道题没有关联任何知识点。",
            "correct_answer": "true",
        }
    )
    await submit(q3, "true")

    async with session_factory() as session:
        events = list(
            await session.scalars(
                select(LearningEvent).where(
                    LearningEvent.student_id == student_id,
                    LearningEvent.event_type == "exercise_answer",
                )
            )
        )
        assert len(events) == 3
        assert {event.dedup_key for event in events} == {
            f"exercise_answer:{q1}",
            f"exercise_answer:{q2}",
            f"exercise_answer:{q3}",
        }
        rows = list(
            await session.scalars(
                select(KnowledgeMastery).where(KnowledgeMastery.student_id == student_id)
            )
        )
        assert len(rows) == 1
        assert rows[0].knowledge_id == k1
        assert rows[0].attempt_count == 2
        assert rows[0].correct_count == 1


async def test_material_events_dedup_and_complete(client, seeded, session_factory):
    context = await setup_context(client, seeded)
    student, teacher = context["student"], context["teacher"]
    k1, k2 = context["knowledge_ids"]
    student_id = seeded["users"]["student"]["id"]
    teacher_id = seeded["users"]["teacher"]["id"]
    material_id = await seed_material(
        session_factory,
        course_id=context["course_id"],
        uploader_id=teacher_id,
        chapter_id=context["chapter_id"],
        knowledge_id=k1,
    )

    for _ in range(2):
        viewed = await client.post(f"/api/v1/materials/{material_id}/view", headers=student)
        assert viewed.status_code == 200, viewed.text
    for _ in range(2):
        downloaded = await client.get(f"/api/v1/materials/{material_id}/download", headers=student)
        assert downloaded.status_code == 200

    completed = await client.post(f"/api/v1/materials/{material_id}/complete", headers=student)
    assert completed.status_code == 200, completed.text
    result = completed.json()["data"]
    assert result == {
        "material_id": material_id,
        "completed": True,
        "created": True,
        "mastery_updated": 1,
    }
    expected_first = round(study_boost(0.25), 4)
    repeated = await client.post(f"/api/v1/materials/{material_id}/complete", headers=student)
    assert repeated.status_code == 200
    assert repeated.json()["data"]["created"] is False
    assert repeated.json()["data"]["mastery_updated"] == 0

    overview = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=student
    )
    data = overview.json()["data"]
    item = find_knowledge(data, k1)
    assert item["mastery"] == expected_first
    assert item["study_count"] == 1
    assert item["attempt_count"] == 0
    assert item["level"] == "weak"
    assert find_knowledge(data, k2)["observed"] is False

    listed = await client.get(
        f"/api/v1/materials?course_id={context['course_id']}", headers=student
    )
    assert listed.json()["data"]["items"][0]["completed_by_me"] is True
    teacher_list = await client.get(
        f"/api/v1/materials?course_id={context['course_id']}", headers=teacher
    )
    assert "completed_by_me" not in teacher_list.json()["data"]["items"][0]

    other = await register_student(client, "mastery_outsider_material")
    denied = await client.post(f"/api/v1/materials/{material_id}/complete", headers=other)
    assert denied.status_code == 403
    teacher_denied = await client.post(f"/api/v1/materials/{material_id}/complete", headers=teacher)
    assert teacher_denied.status_code == 403

    chapter_material_id = await seed_material(
        session_factory,
        course_id=context["course_id"],
        uploader_id=teacher_id,
        chapter_id=context["chapter_id"],
        knowledge_id=None,
        title="章节导学",
        relative_path="mastery/guide.pdf",
    )
    chapter_complete = await client.post(
        f"/api/v1/materials/{chapter_material_id}/complete", headers=student
    )
    assert chapter_complete.status_code == 200, chapter_complete.text
    assert chapter_complete.json()["data"]["mastery_updated"] == 2

    overview = await client.get(
        f"/api/v1/mastery?course_id={context['course_id']}", headers=student
    )
    data = overview.json()["data"]
    assert find_knowledge(data, k1)["mastery"] == round(study_boost(expected_first), 4)
    k2_item = find_knowledge(data, k2)
    assert k2_item["mastery"] == expected_first
    assert k2_item["observed"] is True
    assert k2_item["study_count"] == 1

    async with session_factory() as session:
        event_counts = dict(
            (
                await session.execute(
                    select(LearningEvent.event_type, func.count(LearningEvent.id))
                    .where(LearningEvent.student_id == student_id)
                    .group_by(LearningEvent.event_type)
                )
            ).all()
        )
        assert event_counts == {
            "material_view": 1,
            "material_download": 1,
            "material_complete": 2,
        }
        view_count = await session.scalar(
            select(func.count(MaterialView.id)).where(
                MaterialView.user_id == student_id,
                MaterialView.material_id == material_id,
            )
        )
        assert view_count == 1


async def test_qa_event_recorded_and_course_delete_cleans_tracking(client, seeded, session_factory):
    context = await setup_context(client, seeded)
    student, teacher = context["student"], context["teacher"]
    course_id = context["course_id"]
    k1 = context["knowledge_ids"][0]
    student_id = seeded["users"]["student"]["id"]
    teacher_id = seeded["users"]["teacher"]["id"]

    async with session_factory() as session:
        course = await session.get(Course, course_id)
        assert course is not None
        course.rag_group_id = 321
        await session.commit()

    asked = await client.post(
        "/api/v1/qa/ask",
        headers=student,
        json={"question": "什么是监督学习？", "scope": "course", "course_id": course_id},
    )
    assert asked.status_code == 200, asked.text
    qa_id = asked.json()["data"]["id"]

    teacher_ask = await client.post(
        "/api/v1/qa/ask",
        headers=teacher,
        json={
            "question": "教师提问不应记为学生学习行为",
            "scope": "course",
            "course_id": course_id,
        },
    )
    assert teacher_ask.status_code == 200, teacher_ask.text

    exercise = await client.post(
        "/api/v1/exercises",
        headers=teacher,
        json={
            "course_id": course_id,
            "chapter_id": context["chapter_id"],
            "knowledge_id": k1,
            "type": "judge",
            "stem": "监督学习使用带标签数据。",
            "correct_answer": "true",
        },
    )
    assert exercise.status_code == 201, exercise.text
    submitted = await client.post(
        f"/api/v1/exercises/{exercise.json()['data']['id']}/submit",
        headers=student,
        json={"answer": "true"},
    )
    assert submitted.status_code == 200, submitted.text

    async with session_factory() as session:
        qa_events = list(
            await session.scalars(
                select(LearningEvent).where(
                    LearningEvent.student_id == student_id,
                    LearningEvent.event_type == "qa_ask",
                )
            )
        )
        assert len(qa_events) == 1
        assert qa_events[0].dedup_key == f"qa_ask:{qa_id}"
        assert qa_events[0].payload_json["question"] == "什么是监督学习？"
        assert qa_events[0].course_id == course_id
        teacher_events = await session.scalar(
            select(func.count(LearningEvent.id)).where(LearningEvent.student_id == teacher_id)
        )
        assert teacher_events == 0

    overview = await client.get(f"/api/v1/mastery?course_id={course_id}", headers=student)
    events = overview.json()["data"]["recent_events"]
    assert events[0]["event_type"] in {"exercise_answer", "qa_ask"}
    assert {item["event_type"] for item in events} == {"exercise_answer", "qa_ask"}
    assert find_knowledge(overview.json()["data"], k1)["observed"] is True

    deleted = await client.delete(
        f"/api/v1/courses/{course_id}", headers=teacher, params={"confirm": "true"}
    )
    assert deleted.status_code == 200, deleted.text

    async with session_factory() as session:
        assert (
            await session.scalar(
                select(func.count(LearningEvent.id)).where(LearningEvent.course_id == course_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(KnowledgeMastery.id)).where(
                    KnowledgeMastery.course_id == course_id
                )
            )
            == 0
        )
