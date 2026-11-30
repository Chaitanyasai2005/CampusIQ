"""Per-student subject marks and attendance for one semester."""
from app.extensions import db
from app.models.user import utcnow


class AcademicRecord(db.Model):
    __tablename__ = "academic_records"
    __table_args__ = (
        db.UniqueConstraint(
            "student_id", "subject_id", "academic_year", "semester",
            name="uq_academic_record_student_subject_period",
        ),
        db.CheckConstraint("semester >= 1 AND semester <= 8", name="ck_academic_record_semester"),
        db.CheckConstraint("mid1 IS NULL OR (mid1 >= 0 AND mid1 <= 30)", name="ck_academic_record_mid1"),
        db.CheckConstraint("mid2 IS NULL OR (mid2 >= 0 AND mid2 <= 30)", name="ck_academic_record_mid2"),
        db.CheckConstraint("assignment1 IS NULL OR (assignment1 >= 0 AND assignment1 <= 30)", name="ck_academic_record_assignment1"),
        db.CheckConstraint("assignment2 IS NULL OR (assignment2 >= 0 AND assignment2 <= 30)", name="ck_academic_record_assignment2"),
        db.CheckConstraint("classes_conducted >= 0", name="ck_academic_record_classes_conducted"),
        db.CheckConstraint("classes_attended >= 0 AND classes_attended <= classes_conducted", name="ck_academic_record_classes_attended"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year = db.Column(db.String(9), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    mid1 = db.Column(db.Integer)
    mid2 = db.Column(db.Integer)
    assignment1 = db.Column(db.Integer)
    assignment2 = db.Column(db.Integer)
    classes_conducted = db.Column(db.Integer, nullable=False, default=0)
    classes_attended = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    student = db.relationship("Student")
    subject = db.relationship("Subject")
    teacher = db.relationship("Teacher")
