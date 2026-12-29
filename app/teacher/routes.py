
from datetime import date

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.auth.decorators import teacher_required
from app.extensions import db
from app.models import Student
from app.models.teacher import Teacher
from app.models.academic_structure import Program
from app.admin_mgmt.models import Subject, TeacherSubject
from app.academic.models import AcademicRecord
from app.teacher import bp


def _teacher_profile_or_403():
    profile = current_user.teacher_profile
    if profile is None:
        abort(403)
    return profile


def _assigned_subject_or_404(teacher, subject_id, semester):
    assignment = (
        db.session.query(TeacherSubject)
        .filter_by(
            teacher_id=teacher.id,
            subject_id=subject_id,
            semester=semester,
        )
        .first()
    )

    if assignment is None:
        abort(404)

    subject = db.session.get(Subject, subject_id)

    if (
        subject is None
        or subject.college_id != teacher.college_id
        or subject.program_id is None
    ):
        abort(404)

    program = db.session.get(Program, subject.program_id)

    if (
        program is None
        or program.college_id != teacher.college_id
        or not program.is_active
        or semester > program.total_semesters
    ):
        abort(404)

    return subject


def _students_for_subject(teacher, subject, semester):
    if subject.program_id is None:
        return []

    return (
        db.session.query(Student)
        .join(Student.user)
        .filter(
            Student.college_id == teacher.college_id,
            Student.program_id == subject.program_id,
            Student.current_semester == semester,
            Student.user.has(is_active=True),
        )
        .order_by(Student.roll_number)
        .all()
    )


@bp.route("/")
@teacher_required
def dashboard():
    profile = _teacher_profile_or_403()

    assignments = (
        db.session.query(TeacherSubject, Subject)
        .join(Subject, Subject.id == TeacherSubject.subject_id)
        .filter(
            TeacherSubject.teacher_id == profile.id,
            Subject.college_id == profile.college_id,
            Subject.program_id.isnot(None),
        )
        .order_by(
            Subject.program_id,
            TeacherSubject.semester,
            Subject.name,
        )
        .all()
    )

    # Count distinct active students across assigned program/semester groups.
    visible_student_ids = set()

    for assignment, subject in assignments:
        students = _students_for_subject(
            profile, subject, assignment.semester
        )
        visible_student_ids.update(student.id for student in students)

    active_students = len(visible_student_ids)

    return render_template(
        "teacher/dashboard.html",
        profile=profile,
        assignments=assignments,
        active_students=active_students,
    )


@bp.route("/subjects/<int:subject_id>", methods=["GET", "POST"])
@teacher_required
def subject_detail(subject_id):
    profile = _teacher_profile_or_403()

    semester_raw = request.values.get("semester", "1")

    try:
        semester = int(semester_raw)
    except (TypeError, ValueError):
        abort(400)

    if not 1 <= semester <= 12:
        abort(400)

    subject = _assigned_subject_or_404(
        profile, subject_id, semester
    )

    academic_year = (
        request.values.get("academic_year")
        or f"{date.today().year}-{date.today().year + 1}"
    ).strip()

    if len(academic_year) > 9 or not academic_year:
        abort(400)

    students = _students_for_subject(
        profile, subject, semester
    )

    student_ids = [student.id for student in students]

    if request.method == "POST":
        raw_student_id = request.form.get("student_id", "")

        try:
            student_id = int(raw_student_id)
        except (TypeError, ValueError):
            abort(400)

        student = next(
            (item for item in students if item.id == student_id),
            None,
        )

        if student is None:
            abort(404)

        fields = ("mid1", "mid2", "assignment1", "assignment2")
        values = {}

        try:
            for field in fields:
                raw = request.form.get(field, "").strip()
                value = None if raw == "" else int(raw)

                if value is not None and not 0 <= value <= 30:
                    raise ValueError(
                        f"{field.replace('_', ' ').title()} "
                        "must be between 0 and 30."
                    )

                values[field] = value

            conducted = int(request.form.get("classes_conducted", "0"))
            attended = int(request.form.get("classes_attended", "0"))

            if conducted < 0 or attended < 0 or attended > conducted:
                raise ValueError(
                    "Attendance must be non-negative and attended "
                    "classes cannot exceed conducted classes."
                )

        except ValueError as exc:
            flash(
                str(exc) or "Enter valid whole-number marks and attendance.",
                "danger",
            )
            return redirect(
                url_for(
                    "teacher.subject_detail",
                    subject_id=subject.id,
                    academic_year=academic_year,
                    semester=semester,
                )
            )

        record = (
            db.session.query(AcademicRecord)
            .filter_by(
                student_id=student.id,
                subject_id=subject.id,
                academic_year=academic_year,
                semester=semester,
            )
            .first()
        )

        if record is None:
            record = AcademicRecord(
                student_id=student.id,
                subject_id=subject.id,
                teacher_id=profile.id,
                academic_year=academic_year,
                semester=semester,
            )
            db.session.add(record)

        record.teacher_id = profile.id

        for field, value in values.items():
            setattr(record, field, value)

        record.classes_conducted = conducted
        record.classes_attended = attended

        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash(
                "Could not save this student's record. Please try again.",
                "danger",
            )
        else:
            flash("Marks and attendance saved successfully.", "success")

        return redirect(
            url_for(
                "teacher.subject_detail",
                subject_id=subject.id,
                academic_year=academic_year,
                semester=semester,
            )
        )

    records = {}

    if student_ids:
        records = {
            record.student_id: record
            for record in (
                db.session.query(AcademicRecord)
                .filter(
                    AcademicRecord.subject_id == subject.id,
                    AcademicRecord.academic_year == academic_year,
                    AcademicRecord.semester == semester,
                    AcademicRecord.student_id.in_(student_ids),
                )
                .all()
            )
        }

    return render_template(
        "teacher/subject_detail.html",
        profile=profile,
        subject=subject,
        students=students,
        records=records,
        academic_year=academic_year,
        semester=semester,
    )
