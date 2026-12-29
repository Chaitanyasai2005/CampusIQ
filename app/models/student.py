"""Student profile: extra data for a user whose role is 'student'."""
import re

from sqlalchemy.orm import validates

from app.extensions import db
from app.models.user import Role, utcnow

ROLL_NUMBER_RE = re.compile(r"^[A-Z0-9]{6,20}$")


def normalize_roll_number(value):
    """Upper-case and check a roll number such as 25FFMCA006."""
    if not isinstance(value, str):
        raise ValueError("Roll number is required.")
    value = value.strip().upper()
    if not ROLL_NUMBER_RE.match(value):
        raise ValueError(
            "Roll number must be 6-20 letters/digits with no spaces "
            "(example: 25FFMCA006)."
        )
    return value



class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer,
        db.ForeignKey("colleges.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    roll_number = db.Column(db.String(20), unique=True, nullable=False)

    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=True, index=True,
    )
    program_id = db.Column(
        db.Integer, db.ForeignKey("programs.id", ondelete="RESTRICT"),
        nullable=True, index=True,
    )
    admission_year = db.Column(db.String(9))
    current_semester = db.Column(db.Integer)

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    user = db.relationship("User", back_populates="student_profile")
    college = db.relationship("College")
    department = db.relationship("Department")
    program = db.relationship("Program")

    @validates("current_semester")
    def _validate_current_semester(self, key, value):
        if value is not None:
            value = int(value)
            if value < 1 or value > 12:
                raise ValueError("Semester must be between 1 and 12.")
            if self.program is not None and value > self.program.total_semesters:
                raise ValueError("Semester exceeds this program's duration.")
        return value

    @validates("roll_number")
    def _validate_roll_number(self, key, value):
        return normalize_roll_number(value)

    @validates("user")
    def _validate_user(self, key, user):
        if user is not None and user.role != Role.STUDENT:
            raise ValueError(
                "A Student profile can only belong to a user with the student role."
            )
        return user

    def __repr__(self):
        return f"<Student id={self.id} roll_number={self.roll_number}>"
