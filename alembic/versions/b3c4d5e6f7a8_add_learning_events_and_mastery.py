"""add learning events and knowledge mastery

Revision ID: b3c4d5e6f7a8
Revises: a1b2c3d4e5f6
Create Date: 2026-12-24 18:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3c4d5e6f7a8"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "learning_events",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("student_id", ID_TYPE, nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("course_id", ID_TYPE, nullable=True),
        sa.Column("material_id", ID_TYPE, nullable=True),
        sa.Column("exercise_id", ID_TYPE, nullable=True),
        sa.Column("knowledge_id", ID_TYPE, nullable=True),
        sa.Column("knowledge_base_id", ID_TYPE, nullable=True),
        sa.Column("dedup_key", sa.String(length=128), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_learning_events_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
            name=op.f("fk_learning_events_exercise_id_exercises"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_base_id"],
            ["knowledge_bases.id"],
            name=op.f("fk_learning_events_knowledge_base_id_knowledge_bases"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"],
            ["knowledges.id"],
            name=op.f("fk_learning_events_knowledge_id_knowledges"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_id"],
            ["materials.id"],
            name=op.f("fk_learning_events_material_id_materials"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_learning_events_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learning_events")),
        sa.UniqueConstraint(
            "student_id", "dedup_key", name="uq_learning_event_student_dedup"
        ),
    )
    for column in (
        "student_id",
        "event_type",
        "course_id",
        "material_id",
        "exercise_id",
        "knowledge_id",
        "knowledge_base_id",
        "created_at",
    ):
        op.create_index(
            op.f(f"ix_learning_events_{column}"),
            "learning_events",
            [column],
            unique=False,
        )

    op.create_table(
        "knowledge_mastery",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("student_id", ID_TYPE, nullable=False),
        sa.Column("knowledge_id", ID_TYPE, nullable=False),
        sa.Column("course_id", ID_TYPE, nullable=False),
        sa.Column("mastery", sa.Float(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("study_count", sa.Integer(), nullable=False),
        sa.Column("last_event_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_event_type", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_knowledge_mastery_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"],
            ["knowledges.id"],
            name=op.f("fk_knowledge_mastery_knowledge_id_knowledges"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_knowledge_mastery_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_knowledge_mastery")),
        sa.UniqueConstraint(
            "student_id", "knowledge_id", name="uq_mastery_student_knowledge"
        ),
    )
    op.create_index(
        op.f("ix_knowledge_mastery_student_id"),
        "knowledge_mastery",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_knowledge_mastery_knowledge_id"),
        "knowledge_mastery",
        ["knowledge_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_knowledge_mastery_course_id"),
        "knowledge_mastery",
        ["course_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_knowledge_mastery_course_id"), table_name="knowledge_mastery"
    )
    op.drop_index(
        op.f("ix_knowledge_mastery_knowledge_id"), table_name="knowledge_mastery"
    )
    op.drop_index(
        op.f("ix_knowledge_mastery_student_id"), table_name="knowledge_mastery"
    )
    op.drop_table("knowledge_mastery")

    for column in (
        "created_at",
        "knowledge_base_id",
        "knowledge_id",
        "exercise_id",
        "material_id",
        "course_id",
        "event_type",
        "student_id",
    ):
        op.drop_index(op.f(f"ix_learning_events_{column}"), table_name="learning_events")
    op.drop_table("learning_events")
