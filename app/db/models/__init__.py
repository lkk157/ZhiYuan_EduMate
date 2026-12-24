"""SQLAlchemy models.

Import every model module here so Alembic and ``Base.metadata.create_all`` see
all tables.
"""

from app.db.models.audit import AuditLog
from app.db.models.course import Chapter, Course, CourseEnrollment, Knowledge
from app.db.models.exercise import AnswerRecord, Exercise
from app.db.models.knowledge_base import KnowledgeBase
from app.db.models.mastery import KnowledgeMastery, LearningEvent
from app.db.models.material import Material, MaterialView
from app.db.models.qa import QARecord
from app.db.models.rbac import Permission, Role, User, role_permissions
from app.db.models.recommend import RecommendLog

__all__ = [
    "AnswerRecord",
    "AuditLog",
    "Chapter",
    "Course",
    "CourseEnrollment",
    "Exercise",
    "Knowledge",
    "KnowledgeBase",
    "KnowledgeMastery",
    "LearningEvent",
    "Material",
    "MaterialView",
    "Permission",
    "QARecord",
    "RecommendLog",
    "Role",
    "User",
    "role_permissions",
]
