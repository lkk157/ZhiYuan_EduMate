"""add recommend logs

Revision ID: c4d5e6f7a8b9
Revises: b3c4d5e6f7a8
Create Date: 2026-12-24 19:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c4d5e6f7a8b9"
down_revision: Union[str, None] = "b3c4d5e6f7a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "recommend_logs",
        sa.Column("id", ID_TYPE, autoincrement=True, nullable=False),
        sa.Column("student_id", ID_TYPE, nullable=False),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("variant", sa.String(length=8), nullable=False),
        sa.Column("material_id", ID_TYPE, nullable=False),
        sa.Column("course_id", ID_TYPE, nullable=True),
        sa.Column("knowledge_id", ID_TYPE, nullable=True),
        sa.Column("channel", sa.String(length=24), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("feedback", sa.String(length=16), nullable=True),
        sa.Column("feedback_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["course_id"],
            ["courses.id"],
            name=op.f("fk_recommend_logs_course_id_courses"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["knowledge_id"],
            ["knowledges.id"],
            name=op.f("fk_recommend_logs_knowledge_id_knowledges"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["material_id"],
            ["materials.id"],
            name=op.f("fk_recommend_logs_material_id_materials"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["users.id"],
            name=op.f("fk_recommend_logs_student_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recommend_logs")),
        sa.UniqueConstraint(
            "student_id",
            "request_id",
            "material_id",
            name="uq_recommend_log_request_material",
        ),
    )
    for column in (
        "student_id",
        "request_id",
        "material_id",
        "course_id",
        "knowledge_id",
        "channel",
        "feedback",
        "created_at",
    ):
        op.create_index(
            op.f(f"ix_recommend_logs_{column}"),
            "recommend_logs",
            [column],
            unique=False,
        )


def downgrade() -> None:
    for column in (
        "created_at",
        "feedback",
        "channel",
        "knowledge_id",
        "course_id",
        "material_id",
        "request_id",
        "student_id",
    ):
        op.drop_index(op.f(f"ix_recommend_logs_{column}"), table_name="recommend_logs")
    op.drop_table("recommend_logs")
