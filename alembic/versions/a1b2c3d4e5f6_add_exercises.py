"""add exercise bank and student answer records

Revision ID: a1b2c3d4e5f6
Revises: f6a7b8c9d0e1
Create Date: 2026-12-24 12:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "exercises",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("course_id", ID_TYPE, nullable=False),
        sa.Column("chapter_id", ID_TYPE, nullable=True),
        sa.Column("knowledge_id", ID_TYPE, nullable=True),
        sa.Column("created_by_id", ID_TYPE, nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("stem", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=True),
        sa.Column("correct_answer_json", sa.JSON(), nullable=False),
        sa.Column("keywords_json", sa.JSON(), nullable=True),
        sa.Column("analysis", sa.Text(), nullable=True),
        sa.Column("difficulty", sa.Integer(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["chapter_id"],
            ["chapters.id"],
            name=op.f("fk_exercises_chapter_id_chapters"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_exercises_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_exercises_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"],
            ["knowledges.id"],
            name=op.f("fk_exercises_knowledge_id_knowledges"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exercises")),
    )
    op.create_index(op.f("ix_exercises_chapter_id"), "exercises", ["chapter_id"], unique=False)
    op.create_index(op.f("ix_exercises_course_id"), "exercises", ["course_id"], unique=False)
    op.create_index(
        op.f("ix_exercises_created_by_id"), "exercises", ["created_by_id"], unique=False
    )
    op.create_index(op.f("ix_exercises_is_deleted"), "exercises", ["is_deleted"], unique=False)
    op.create_index(op.f("ix_exercises_knowledge_id"), "exercises", ["knowledge_id"], unique=False)
    op.create_index(op.f("ix_exercises_type"), "exercises", ["type"], unique=False)

    op.create_table(
        "answer_records",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("exercise_id", ID_TYPE, nullable=False),
        sa.Column("student_id", ID_TYPE, nullable=False),
        sa.Column("course_id", ID_TYPE, nullable=False),
        sa.Column("answer_json", sa.JSON(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_answer_records_course_id_courses"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["exercise_id"],
            ["exercises.id"],
            name=op.f("fk_answer_records_exercise_id_exercises"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_answer_records_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_answer_records")),
        sa.UniqueConstraint(
            "exercise_id",
            "student_id",
            name="uq_answer_record_exercise_student",
        ),
    )
    op.create_index(
        op.f("ix_answer_records_course_id"), "answer_records", ["course_id"], unique=False
    )
    op.create_index(
        op.f("ix_answer_records_exercise_id"),
        "answer_records",
        ["exercise_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_answer_records_is_correct"), "answer_records", ["is_correct"], unique=False
    )
    op.create_index(
        op.f("ix_answer_records_student_id"), "answer_records", ["student_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_answer_records_student_id"), table_name="answer_records")
    op.drop_index(op.f("ix_answer_records_is_correct"), table_name="answer_records")
    op.drop_index(op.f("ix_answer_records_exercise_id"), table_name="answer_records")
    op.drop_index(op.f("ix_answer_records_course_id"), table_name="answer_records")
    op.drop_table("answer_records")
    op.drop_index(op.f("ix_exercises_type"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_knowledge_id"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_is_deleted"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_created_by_id"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_course_id"), table_name="exercises")
    op.drop_index(op.f("ix_exercises_chapter_id"), table_name="exercises")
    op.drop_table("exercises")
