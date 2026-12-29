"""College-scoped departments and academic programs."""
from app.extensions import db
from app.models.user import utcnow


class Department(db.Model):
    __tablename__ = "departments"
    __table_args__ = (
        db.UniqueConstraint("college_id", "code", name="uq_department_college_code"),
        db.UniqueConstraint("college_id", "name", name="uq_department_college_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer, db.ForeignKey("colleges.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    code = db.Column(db.String(30), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    college = db.relationship("College")


class Program(db.Model):
    __tablename__ = "programs"
    __table_args__ = (
        db.UniqueConstraint("college_id", "code", name="uq_program_college_code"),
        db.CheckConstraint(
            "total_semesters >= 1 AND total_semesters <= 12",
            name="ck_program_total_semesters",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer, db.ForeignKey("colleges.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    department_id = db.Column(
        db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False, index=True,
    )
    code = db.Column(db.String(30), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    qualification = db.Column(db.String(80))
    total_semesters = db.Column(db.Integer, nullable=False)
    duration_years = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    college = db.relationship("College")
    department = db.relationship("Department")
