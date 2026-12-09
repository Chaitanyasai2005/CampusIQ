
"""College-scoped academic models and teacher-subject assignments."""
from .compat import Teacher, db, utcnow


class Subject(db.Model):
    __tablename__ = "subjects"
    __table_args__ = (
        db.UniqueConstraint(
            "college_id", "code", name="uq_subject_college_code"
        ),
        db.UniqueConstraint(
            "college_id", "name", name="uq_subject_college_name"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer,
        db.ForeignKey("colleges.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    code = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    college = db.relationship("College")

    def __repr__(self):
        return f"<Subject {self.code}>"


class TeacherSubject(db.Model):
    __tablename__ = "teacher_subjects"
    __table_args__ = (
        db.UniqueConstraint(
            "teacher_id", "subject_id", name="uq_teacher_subject"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(
        db.Integer,
        db.ForeignKey(f"{Teacher.__tablename__}.id"),
        nullable=False,
        index=True,
    )
    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subjects.id"),
        nullable=False,
        index=True,
    )
    assigned_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    subject = db.relationship(Subject)

    def __repr__(self):
        return f"<TeacherSubject t={self.teacher_id} s={self.subject_id}>"
