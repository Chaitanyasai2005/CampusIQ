
from flask import render_template
from flask_login import current_user

from app.auth.decorators import student_required
from app.extensions import db
from app.academic.models import AcademicRecord
from app.student import bp


@bp.route("/")
@student_required
def dashboard():
    profile = current_user.student_profile

    records = []
    subject_rows = []
    total_conducted = 0
    total_attended = 0

    if profile is not None:
        records = (
            db.session.query(AcademicRecord)
            .filter(AcademicRecord.student_id == profile.id)
            .order_by(
                AcademicRecord.academic_year.desc(),
                AcademicRecord.semester,
            )
            .all()
        )

        for record in records:
            conducted = record.classes_conducted or 0
            attended = record.classes_attended or 0

            attendance = (
                round(attended / conducted * 100, 1)
                if conducted > 0
                else None
            )

            subject_rows.append({
                "record": record,
                "attendance": attendance,
            })

            total_conducted += conducted
            total_attended += attended

    overall_attendance = (
        round(total_attended / total_conducted * 100, 1)
        if total_conducted > 0
        else None
    )

    if overall_attendance is None:
        attendance_status = "Awaiting Data"
        attendance_level = "unknown"
        attendance_message = (
            "Your attendance status will appear after your teacher "
            "updates attendance records."
        )
    elif overall_attendance < 75:
        attendance_status = "At Risk"
        attendance_level = "danger"
        attendance_message = (
            "Your attendance is below 75%. Please improve your attendance "
            "and contact your teacher if you need support."
        )
    elif overall_attendance < 85:
        attendance_status = "Needs Attention"
        attendance_level = "warning"
        attendance_message = (
            "Your attendance is above 75%, but maintaining 85% or more "
            "will help you stay on track."
        )
    else:
        attendance_status = "Healthy"
        attendance_level = "success"
        attendance_message = (
            "Your attendance is on track. Keep maintaining this consistency."
        )

    return render_template(
        "student/dashboard.html",
        profile=profile,
        records=records,
        subject_rows=subject_rows,
        total_subjects=len(records),
        total_conducted=total_conducted,
        total_attended=total_attended,
        overall_attendance=overall_attendance,
        attendance_status=attendance_status,
        attendance_level=attendance_level,
        attendance_message=attendance_message,
    )
