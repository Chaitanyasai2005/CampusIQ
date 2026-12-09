"""Teacher profile: extra data for a user whose role is 'teacher'."""
import re

from sqlalchemy.orm import validates

from app.extensions import db
from app.models.user import Role, utcnow

TEACHER_ID_RE = re.compile(r"^[A-Z0-9_-]{3,20}$")


def normalize_teacher_id(value):
    """Upper-case and check a teacher ID (the teacher's login name)."""
    if not isinstance(value, str):
        raise ValueError("Teacher ID is required.")
    value = value.strip().upper()
    if not TEACHER_ID_RE.match(value):
        raise ValueError(
            "Teacher ID must be 3-20 characters: letters, digits, "
            "hyphen or underscore."
        )
    return value



class Teacher(db.Model):
    __tablename__ = "teachers"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer,
        db.ForeignKey("colleges.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    # One teacher profile per user.
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    teacher_id = db.Column(db.String(20), unique=True, nullable=False)
    department = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="teacher_profile")
    college = db.relationship("College")

    @validates("teacher_id")
    def _validate_teacher_id(self, key, value):
        return normalize_teacher_id(value)

    @validates("department")
    def _validate_department(self, key, value):
        if value is None:
            return None
        value = " ".join(str(value).split())
        if len(value) > 100:
            raise ValueError("Department must be at most 100 characters.")
        return value or None

    @validates("user")
    def _validate_user(self, key, user):
        if user is not None and user.role != Role.TEACHER:
            raise ValueError(
                "A Teacher profile can only belong to a user with the teacher role."
            )
        return user

    def __repr__(self):
        return f"<Teacher id={self.id} teacher_id={self.teacher_id}>"
