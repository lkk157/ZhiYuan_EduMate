"""Course deletion: permissions, confirmation, cascade cleanup and RAG sync."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.errors import RagError
from app.db.models.audit import AuditLog
from app.db.models.course import Chapter, Course, CourseEnrollment, Knowledge
from app.db.models.exercise import AnswerRecord, Exercise
from app.db.models.material import Material, MaterialView
from app.db.models.qa import QARecord
from app.db.models.rbac import User
from app.main import app
from app.services.rag_client import get_rag_client


class FakeRagClient:
    def __init__(self) -> None:
        self.deletes: list[dict] = []
        self.fail_deletes = 0

    async def delete_document(self, group_id: int, doc_id: int) -> bool:
        if self.fail_deletes > 0:
            self.fail_deletes -= 1
            raise RagError("模拟 RAG 删除失败")
        self.deletes.append({"by": "id", "group_id": group_id, "doc_id": doc_id})
        return True

    async def delete_document_by_name(self, group_id: int, file_name: str) -> bool:
        if self.fail_deletes > 0:
            self.fail_deletes -= 1
            raise RagError("模拟 RAG 删除失败")
        self.deletes.append({"by": "name", "group_id": group_id, "file_name": file_name})
        return True


@pytest.fixture
def fake_rag() -> FakeRagClient:
    return FakeRagClient()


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


async def create_draft_course(client, headers, *, title: str = "待删除课程") -> dict:
    created = await client.post(
        "/api/v1/courses",
        headers=headers,
        json={"title": title, "description": "课程删除测试"},
    )
    assert created.status_code == 201, created.text
    course = created.json()["data"]
    chapter = await client.post(
        f"/api/v1/courses/{course['id']}/chapters",
        headers=headers,
        json={"title": "第一章", "order_no": 0},
    )
    assert chapter.status_code == 201, chapter.text
    chapter_id = chapter.json()["data"]["id"]
    knowledge = await client.post(
        f"/api/v1/courses/{course['id']}/chapters/{chapter_id}/knowledges",
        headers=headers,
        json={"name": "监督学习", "difficulty": 2},
    )
    assert knowledge.status_code == 201, knowledge.text
    return course


async def create_approved_course(client, teacher, admin, *, title: str = "已发布待删课程") -> dict:
    course = await create_draft_course(client, teacher, title=title)
    submitted = await client.post(f"/api/v1/courses/{course['id']}/submit", headers=teacher)
    assert submitted.status_code == 200, submitted.text
    reviewed = await client.post(
        f"/api/v1/courses/{course['id']}/review",
        headers=admin,
        json={"decision": "approve", "comment": "内容完整"},
    )
    assert reviewed.status_code == 200, reviewed.text
    return reviewed.json()["data"]


async def fetch_user_id(session_factory, username: str) -> int:
    async with session_factory() as session:
        user_id = await session.scalar(select(User.id).where(User.username == username))
    assert user_id is not None
    return int(user_id)


async def seed_indexed_material(
    session_factory, *, course_id: int, teacher_id: int
) -> tuple[int, Path]:
    upload_root = get_settings().upload_path
    relative = Path(f"course-{course_id}") / "lecture.pdf"
    absolute = upload_root / relative
    absolute.parent.mkdir(parents=True, exist_ok=True)
    absolute.write_bytes(b"%PDF-1.4 course delete test")
    async with session_factory() as session:
        course = await session.get(Course, course_id)
        assert course is not None
        course.rag_group_id = 700
        material = Material(
            scope="course",
            course_id=course_id,
            uploader_id=teacher_id,
            title="第一章讲义",
            source_filename="lecture.pdf",
            rag_filename="m0__lecture.pdf",
            file_path=relative.as_posix(),
            file_type=".pdf",
            file_size=absolute.stat().st_size,
            index_status="indexed",
            status="approved",
            vector_doc_id="9001",
        )
        session.add(material)
        await session.commit()
        return material.id, absolute


async def test_teacher_deletes_draft_course_and_children(client, seeded, session_factory):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    course = await create_draft_course(client, teacher)
    course_id = course["id"]

    deleted = await client.delete(f"/api/v1/courses/{course_id}", headers=teacher)
    assert deleted.status_code == 200, deleted.text
    body = deleted.json()["data"]
    assert body["deleted"] is True
    assert body["course_id"] == course_id
    assert body["removed"]["chapters"] == 1
    assert body["removed"]["knowledges"] == 1
    assert body["removed"]["students"] == 0

    missing = await client.get(f"/api/v1/courses/{course_id}", headers=admin)
    assert missing.status_code == 404
    listed = await client.get("/api/v1/courses", headers=teacher, params={"page_size": 100})
    assert course_id not in {item["id"] for item in listed.json()["data"]["items"]}

    async with session_factory() as session:
        assert (
            await session.scalar(select(func.count(Course.id)).where(Course.id == course_id)) == 0
        )
        assert (
            await session.scalar(
                select(func.count(Chapter.id)).where(Chapter.course_id == course_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(Knowledge.id)).where(Knowledge.course_id == course_id)
            )
            == 0
        )
        audit = await session.scalar(
            select(AuditLog).where(
                AuditLog.action == "course.delete",
                AuditLog.target_type == "course",
                AuditLog.target_id == str(course_id),
            )
        )
        assert audit is not None
        assert audit.detail["title"] == course["title"]


async def test_delete_permissions_and_pending_lock(client, seeded):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    student = await auth_headers(client, "student", seeded["password"])

    created = await client.post(
        "/api/v1/admin/users",
        headers=admin,
        json={
            "username": "teacher_del_other",
            "password": "TeacherPass123!",
            "email": "teacher_del_other@example.com",
            "role": "teacher",
        },
    )
    assert created.status_code == 201, created.text
    other_teacher = await auth_headers(client, "teacher_del_other", "TeacherPass123!")

    course = await create_draft_course(client, teacher)
    course_id = course["id"]

    student_delete = await client.delete(f"/api/v1/courses/{course_id}", headers=student)
    assert student_delete.status_code == 403
    other_delete = await client.delete(f"/api/v1/courses/{course_id}", headers=other_teacher)
    assert other_delete.status_code == 403

    submitted = await client.post(f"/api/v1/courses/{course_id}/submit", headers=teacher)
    assert submitted.status_code == 200, submitted.text
    pending_delete = await client.delete(f"/api/v1/courses/{course_id}", headers=teacher)
    assert pending_delete.status_code == 409
    assert "审核" in pending_delete.json()["message"]
    still_there = await client.get(f"/api/v1/courses/{course_id}", headers=teacher)
    assert still_there.status_code == 200


async def test_published_course_requires_confirm_and_cascades(
    client, seeded, session_factory, fake_rag
):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    student = await auth_headers(client, "student", seeded["password"])
    course = await create_approved_course(client, teacher, admin)
    course_id = course["id"]

    joined = await client.post(
        "/api/v1/courses/join",
        headers=student,
        json={"invite_code": course["invite_code"]},
    )
    assert joined.status_code == 200, joined.text

    exercise = await client.post(
        "/api/v1/exercises",
        headers=teacher,
        json={
            "course_id": course_id,
            "type": "judge",
            "stem": "聚类属于监督学习。",
            "correct_answer": "false",
        },
    )
    assert exercise.status_code == 201, exercise.text
    exercise_id = exercise.json()["data"]["id"]
    submitted = await client.post(
        f"/api/v1/exercises/{exercise_id}/submit",
        headers=student,
        json={"answer": "false"},
    )
    assert submitted.status_code == 200, submitted.text

    teacher_id = await fetch_user_id(session_factory, "teacher")
    student_id = await fetch_user_id(session_factory, "student")
    material_id, material_file = await seed_indexed_material(
        session_factory, course_id=course_id, teacher_id=teacher_id
    )
    async with session_factory() as session:
        session.add(MaterialView(user_id=student_id, material_id=material_id))
        qa = QARecord(
            user_id=student_id,
            course_id=course_id,
            scope="course",
            question="什么是监督学习？",
            answer="使用带标签数据训练模型。",
            references_json=[],
            hit=True,
            status="success",
            latency_ms=12,
        )
        session.add(qa)
        await session.commit()
        qa_id = qa.id

    unconfirmed = await client.delete(f"/api/v1/courses/{course_id}", headers=teacher)
    assert unconfirmed.status_code == 409
    assert "1 名学生" in unconfirmed.json()["message"]
    still_there = await client.get(f"/api/v1/courses/{course_id}", headers=teacher)
    assert still_there.status_code == 200
    assert material_file.exists()

    deleted = await client.delete(
        f"/api/v1/courses/{course_id}", headers=teacher, params={"confirm": "true"}
    )
    assert deleted.status_code == 200, deleted.text
    body = deleted.json()["data"]
    assert body["removed"] == {
        "chapters": 1,
        "knowledges": 1,
        "materials": 1,
        "exercises": 1,
        "answer_records": 1,
        "students": 1,
        "rag_vectors": 1,
    }
    assert fake_rag.deletes == [{"by": "id", "group_id": 700, "doc_id": 9001}]
    assert not material_file.exists()

    missing = await client.get(f"/api/v1/courses/{course_id}", headers=teacher)
    assert missing.status_code == 404
    practice = await client.get("/api/v1/exercises/practice/courses", headers=student)
    assert course_id not in {item["course_id"] for item in practice.json()["data"]["items"]}
    teacher_courses = await client.get("/api/v1/exercises/courses", headers=teacher)
    assert course_id not in {item["course_id"] for item in teacher_courses.json()["data"]["items"]}

    async with session_factory() as session:
        assert (
            await session.scalar(select(func.count(Course.id)).where(Course.id == course_id)) == 0
        )
        assert (
            await session.scalar(
                select(func.count(CourseEnrollment.id)).where(
                    CourseEnrollment.course_id == course_id
                )
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(Exercise.id)).where(Exercise.course_id == course_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(AnswerRecord.id)).where(AnswerRecord.course_id == course_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(Material.id)).where(Material.course_id == course_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count(MaterialView.id)).where(MaterialView.material_id == material_id)
            )
            == 0
        )
        qa = await session.get(QARecord, qa_id)
        assert qa is not None
        assert qa.course_id is None


async def test_delete_aborts_when_rag_delete_fails(client, seeded, session_factory, fake_rag):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    course = await create_draft_course(client, teacher, title="RAG 失败保留课程")
    course_id = course["id"]
    teacher_id = await fetch_user_id(session_factory, "teacher")
    material_id, material_file = await seed_indexed_material(
        session_factory, course_id=course_id, teacher_id=teacher_id
    )
    fake_rag.fail_deletes = 1

    failed = await client.delete(f"/api/v1/courses/{course_id}", headers=teacher)
    assert failed.status_code == 502
    retained = await client.get(f"/api/v1/courses/{course_id}", headers=teacher)
    assert retained.status_code == 200
    assert material_file.exists()
    async with session_factory() as session:
        assert (
            await session.scalar(select(func.count(Material.id)).where(Material.id == material_id))
            == 1
        )


async def test_delete_rejects_course_with_material_being_indexed(client, seeded, session_factory):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    course = await create_draft_course(client, teacher, title="索引中课程")
    course_id = course["id"]
    teacher_id = await fetch_user_id(session_factory, "teacher")
    async with session_factory() as session:
        session.add(
            Material(
                scope="course",
                course_id=course_id,
                uploader_id=teacher_id,
                title="索引中的资料",
                source_filename="indexing.pdf",
                rag_filename="m0__indexing.pdf",
                file_path="",
                file_type=".pdf",
                file_size=1,
                index_status="indexing",
                status="approved",
            )
        )
        await session.commit()

    blocked = await client.delete(f"/api/v1/courses/{course_id}", headers=teacher)
    assert blocked.status_code == 409
    assert "索引" in blocked.json()["message"]
    still_there = await client.get(f"/api/v1/courses/{course_id}", headers=teacher)
    assert still_there.status_code == 200
