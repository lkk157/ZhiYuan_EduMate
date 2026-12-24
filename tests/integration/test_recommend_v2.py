"""Personalized recommendation v2: recall channels, A/B, logs and feedback."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.db.models.knowledge_base import KnowledgeBase
from app.db.models.material import Material
from app.db.models.recommend import RecommendLog
from app.services import recommend_service


@pytest.fixture(autouse=True)
def disable_recommend_cache(monkeypatch):
    async def fake_get(key: str):
        return None

    async def fake_set(key: str, value, *, ttl: int = 60):
        return False

    monkeypatch.setattr(recommend_service, "cache_get_json", fake_get)
    monkeypatch.setattr(recommend_service, "cache_set_json", fake_set)


async def auth_headers(client, username: str, password: str) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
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


async def build_course(client, teacher, admin, *, title: str):
    created = await client.post("/api/v1/courses", headers=teacher, json={"title": title})
    assert created.status_code == 201, created.text
    course_id = created.json()["data"]["id"]
    chapters = []
    for index, chapter_title in enumerate(["第一章 基础", "第二章 进阶"]):
        chapter = await client.post(
            f"/api/v1/courses/{course_id}/chapters",
            headers=teacher,
            json={"title": chapter_title, "order_no": index},
        )
        assert chapter.status_code == 201, chapter.text
        chapter_id = chapter.json()["data"]["id"]
        knowledge = await client.post(
            f"/api/v1/courses/{course_id}/chapters/{chapter_id}/knowledges",
            headers=teacher,
            json={"name": f"{chapter_title}知识点", "difficulty": 2},
        )
        assert knowledge.status_code == 201, knowledge.text
        chapters.append(
            {
                "id": chapter_id,
                "title": chapter_title,
                "knowledge_id": knowledge.json()["data"]["id"],
            }
        )
    await client.post(f"/api/v1/courses/{course_id}/submit", headers=teacher)
    approved = await client.post(
        f"/api/v1/courses/{course_id}/review",
        headers=admin,
        json={"decision": "approve"},
    )
    assert approved.status_code == 200, approved.text
    return {**approved.json()["data"], "chapters": chapters}


async def add_material(
    session_factory,
    *,
    uploader_id: int,
    course_id: int | None = None,
    chapter_id: int | None = None,
    knowledge_id: int | None = None,
    title: str,
    view_count: int = 0,
    download_count: int = 0,
    status: str = "approved",
    index_status: str = "indexed",
) -> int:
    async with session_factory() as session:
        material = Material(
            scope="course" if course_id is not None else "personal",
            course_id=course_id,
            chapter_id=chapter_id,
            knowledge_id=knowledge_id,
            uploader_id=uploader_id,
            title=title,
            source_filename=f"{title}.pdf",
            rag_filename="",
            file_path=f"test/{title}.pdf",
            file_type=".pdf",
            file_size=10,
            status=status,
            index_status=index_status,
            view_count=view_count,
            download_count=download_count,
        )
        session.add(material)
        await session.flush()
        material.rag_filename = f"m{material.id}__{title}.pdf"
        await session.commit()
        return material.id


async def add_personal_material(session_factory, *, student_id: int, title: str) -> int:
    async with session_factory() as session:
        kb = KnowledgeBase(owner_id=student_id, name="我的推荐笔记库", is_default=True)
        session.add(kb)
        await session.flush()
        material = Material(
            scope="personal",
            knowledge_base_id=kb.id,
            owner_id=student_id,
            uploader_id=student_id,
            title=title,
            source_filename=f"{title}.pdf",
            rag_filename="",
            file_path=f"test/{title}.pdf",
            file_type=".pdf",
            file_size=10,
            status="approved",
            index_status="indexed",
        )
        session.add(material)
        await session.flush()
        material.rag_filename = f"m{material.id}__{title}.pdf"
        await session.commit()
        return material.id


async def setup_catalogue(client, seeded, session_factory):
    teacher = await auth_headers(client, "teacher", seeded["password"])
    admin = await auth_headers(client, "admin", seeded["password"])
    student = await auth_headers(client, "student", seeded["password"])

    course_a = await build_course(client, teacher, admin, title="推荐 v2 课程 A")
    course_b = await build_course(client, teacher, admin, title="未加入课程 B")
    joined = await client.post(
        "/api/v1/courses/join",
        headers=student,
        json={"invite_code": course_a["invite_code"]},
    )
    assert joined.status_code == 200, joined.text

    ch1, ch2 = course_a["chapters"]
    teacher_id = seeded["users"]["teacher"]["id"]
    ids = {
        "a1": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch1["id"],
            knowledge_id=ch1["knowledge_id"],
            title="A1 监督学习讲义",
            view_count=10,
            download_count=5,
        ),
        "a2": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch1["id"],
            knowledge_id=ch1["knowledge_id"],
            title="A2 监督学习练习",
            view_count=2,
        ),
        "a3": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch1["id"],
            knowledge_id=ch2["knowledge_id"],
            title="A3 基础补充",
            view_count=1,
        ),
        "a4": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch2["id"],
            knowledge_id=ch2["knowledge_id"],
            title="A4 进阶热门",
            view_count=80,
        ),
        "pending": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch1["id"],
            knowledge_id=ch1["knowledge_id"],
            title="A5 待审核",
            view_count=999,
            status="pending",
        ),
        "not_indexed": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_a["id"],
            chapter_id=ch1["id"],
            knowledge_id=ch1["knowledge_id"],
            title="A6 未索引",
            view_count=999,
            index_status="pending",
        ),
        "b1": await add_material(
            session_factory,
            uploader_id=teacher_id,
            course_id=course_b["id"],
            chapter_id=course_b["chapters"][0]["id"],
            knowledge_id=course_b["chapters"][0]["knowledge_id"],
            title="B1 其他课程",
            view_count=1000,
        ),
    }
    return {
        "teacher": teacher,
        "admin": admin,
        "student": student,
        "course_a": course_a,
        "course_b": course_b,
        "chapters": {"ch1": ch1, "ch2": ch2},
        "materials": ids,
    }


async def create_weak_knowledge(client, context):
    """Answer a linked exercise wrong so ch1 knowledge becomes weak."""
    ch1 = context["chapters"]["ch1"]
    created = await client.post(
        "/api/v1/exercises",
        headers=context["teacher"],
        json={
            "course_id": context["course_a"]["id"],
            "chapter_id": ch1["id"],
            "knowledge_id": ch1["knowledge_id"],
            "type": "single",
            "stem": "监督学习依赖哪类数据？",
            "options": [
                {"key": "A", "text": "带标签数据"},
                {"key": "B", "text": "无标签数据"},
            ],
            "correct_answer": "A",
        },
    )
    assert created.status_code == 201, created.text
    exercise_id = created.json()["data"]["id"]
    submitted = await client.post(
        f"/api/v1/exercises/{exercise_id}/submit",
        headers=context["student"],
        json={"answer": "B"},
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["data"]["is_correct"] is False


def force_variant(monkeypatch, variant: str) -> None:
    monkeypatch.setattr(recommend_service, "_variant_for", lambda user: variant)


async def test_treatment_recalls_weak_knowledge_and_logs_impressions(
    client, seeded, session_factory, monkeypatch
):
    context = await setup_catalogue(client, seeded, session_factory)
    materials = context["materials"]
    await create_weak_knowledge(client, context)
    force_variant(monkeypatch, "B")

    response = await client.get("/api/v1/recommendations", headers=context["student"])
    assert response.status_code == 200, response.text
    data = response.json()["data"]

    assert data["variant"] == "B"
    assert data["request_id"]
    items = data["items"]
    assert items, "treatment variant should return personalized items"
    # Weak-knowledge materials outrank the hot-only channel.
    assert items[0]["id"] == materials["a1"]
    assert items[0]["channel"] == "weak_knowledge"
    assert items[0]["channel_label"] == "薄弱知识点"
    assert "掌握度" in items[0]["reason"]
    assert "第一章 基础知识点" in items[0]["reason"]
    assert {item["id"] for item in items[:2]} == {materials["a1"], materials["a2"]}
    assert all(item["rank"] == index for index, item in enumerate(items, start=1))
    assert [item["score"] for item in items] == sorted(
        (item["score"] for item in items), reverse=True
    )
    channels = {item["channel"] for item in items}
    assert "weak_knowledge" in channels and "hot" in channels
    for hidden in ("pending", "not_indexed", "b1"):
        assert materials[hidden] not in {item["id"] for item in items}
    # Legacy groups are preserved for the existing UI.
    assert set(data["groups"]) == {"hot", "same_chapter", "similar"}

    async with session_factory() as session:
        logs = (
            await session.scalars(
                select(RecommendLog)
                .where(
                    RecommendLog.student_id == seeded["users"]["student"]["id"],
                    RecommendLog.request_id == data["request_id"],
                )
                .order_by(RecommendLog.rank)
            )
        ).all()
    assert len(logs) == len(items)
    assert [log.material_id for log in logs] == [item["id"] for item in items]
    assert [log.rank for log in logs] == list(range(1, len(items) + 1))
    assert all(log.variant == "B" for log in logs)
    assert logs[0].channel == "weak_knowledge"
    assert logs[0].reason and "掌握度" in logs[0].reason


async def test_control_variant_skips_weak_and_personal_channels(
    client, seeded, session_factory, monkeypatch
):
    context = await setup_catalogue(client, seeded, session_factory)
    personal_id = await add_personal_material(
        session_factory,
        student_id=seeded["users"]["student"]["id"],
        title="我的监督学习笔记",
    )
    await create_weak_knowledge(client, context)

    force_variant(monkeypatch, "A")
    control = await client.get("/api/v1/recommendations", headers=context["student"])
    assert control.status_code == 200, control.text
    control_data = control.json()["data"]
    assert control_data["variant"] == "A"
    control_channels = {item["channel"] for item in control_data["items"]}
    assert control_channels <= {"hot", "same_chapter", "similar"}
    assert personal_id not in {item["id"] for item in control_data["items"]}

    force_variant(monkeypatch, "B")
    treatment = await client.get("/api/v1/recommendations", headers=context["student"])
    treatment_data = treatment.json()["data"]
    treatment_channels = {item["channel"] for item in treatment_data["items"]}
    assert "weak_knowledge" in treatment_channels
    assert "personal" in treatment_channels
    personal_item = next(item for item in treatment_data["items"] if item["id"] == personal_id)
    assert personal_item["channel"] == "personal"
    assert personal_item["channel_label"] == "个人知识库"
    assert "我的推荐笔记库" in personal_item["reason"]

    async with session_factory() as session:
        variants = (
            await session.scalars(
                select(RecommendLog.variant).where(
                    RecommendLog.request_id.in_(
                        [control_data["request_id"], treatment_data["request_id"]]
                    )
                )
            )
        ).all()
    assert set(variants) == {"A", "B"}


async def test_feedback_dislike_excludes_and_like_is_recorded(
    client, seeded, session_factory, monkeypatch
):
    context = await setup_catalogue(client, seeded, session_factory)
    force_variant(monkeypatch, "B")
    student_id = seeded["users"]["student"]["id"]

    first = await client.get("/api/v1/recommendations", headers=context["student"])
    data = first.json()["data"]
    request_id = data["request_id"]
    target = data["items"][0]

    disliked = await client.post(
        "/api/v1/recommendations/feedback",
        headers=context["student"],
        json={
            "material_id": target["id"],
            "action": "dislike",
            "request_id": request_id,
        },
    )
    assert disliked.status_code == 200, disliked.text
    assert disliked.json()["data"]["action"] == "dislike"

    second = await client.get("/api/v1/recommendations", headers=context["student"])
    next_items = second.json()["data"]["items"]
    assert target["id"] not in {item["id"] for item in next_items}
    liked_target = next_items[0]
    liked = await client.post(
        "/api/v1/recommendations/feedback",
        headers=context["student"],
        json={
            "material_id": liked_target["id"],
            "action": "like",
            "request_id": second.json()["data"]["request_id"],
        },
    )
    assert liked.status_code == 200, liked.text

    third = await client.get("/api/v1/recommendations", headers=context["student"])
    assert liked_target["id"] in {item["id"] for item in third.json()["data"]["items"]}

    async with session_factory() as session:
        rows = (
            await session.scalars(
                select(RecommendLog).where(
                    RecommendLog.student_id == student_id,
                    RecommendLog.material_id.in_([target["id"], liked_target["id"]]),
                )
            )
        ).all()
    feedback_by_material = {}
    for row in rows:
        if row.feedback:
            feedback_by_material[row.material_id] = row.feedback
    assert feedback_by_material[target["id"]] == "dislike"
    assert feedback_by_material[liked_target["id"]] == "like"

    invalid = await client.post(
        "/api/v1/recommendations/feedback",
        headers=context["student"],
        json={"material_id": target["id"], "action": "love"},
    )
    assert invalid.status_code == 422
    forbidden = await client.post(
        "/api/v1/recommendations/feedback",
        headers=context["teacher"],
        json={"material_id": target["id"], "action": "like"},
    )
    assert forbidden.status_code == 403
    missing = await client.post(
        "/api/v1/recommendations/feedback",
        headers=context["student"],
        json={"material_id": 999999, "action": "like"},
    )
    assert missing.status_code == 404


async def test_cold_start_uses_hot_only_and_completed_material_is_excluded(
    client, seeded, session_factory, monkeypatch
):
    context = await setup_catalogue(client, seeded, session_factory)
    force_variant(monkeypatch, "B")

    cold = await client.get("/api/v1/recommendations", headers=context["student"])
    assert cold.status_code == 200, cold.text
    cold_items = cold.json()["data"]["items"]
    assert [item["id"] for item in cold_items] == [
        context["materials"]["a4"],
        context["materials"]["a1"],
        context["materials"]["a2"],
        context["materials"]["a3"],
    ]
    assert {item["channel"] for item in cold_items} == {"hot"}

    completed = await client.post(
        f"/api/v1/materials/{context['materials']['a4']}/complete",
        headers=context["student"],
    )
    assert completed.status_code == 200, completed.text
    after = await client.get("/api/v1/recommendations", headers=context["student"])
    after_ids = {item["id"] for item in after.json()["data"]["items"]}
    assert context["materials"]["a4"] not in after_ids
    assert context["materials"]["a1"] in after_ids

    fresh = await register_student(client, "fresh_recommend_v2")
    empty = await client.get("/api/v1/recommendations", headers=fresh)
    assert empty.status_code == 200, empty.text
    empty_data = empty.json()["data"]
    assert empty_data["items"] == []
    assert empty_data["variant"] in {"A", "B"}
    assert empty_data["request_id"]


async def test_home_exposes_personalized_items_and_variant(
    client, seeded, session_factory, monkeypatch
):
    context = await setup_catalogue(client, seeded, session_factory)
    force_variant(monkeypatch, "B")
    home = await client.get("/api/v1/home/overview", headers=context["student"])
    assert home.status_code == 200, home.text
    payload = home.json()["data"]
    recommendations = payload["recommendations"]
    assert recommendations["variant"] == "B"
    assert recommendations["request_id"]
    assert len(recommendations["items"]) == 4
    assert recommendations["items"][0]["channel_label"]
    # Legacy stats/recommendation_count stay untouched.
    assert payload["stats"]["recommendation_count"] == 4
