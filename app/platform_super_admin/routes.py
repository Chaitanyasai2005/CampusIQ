
"""Platform-level administration routes."""

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.platform_super_admin import bp
from app.auth.decorators import platform_super_admin_required

from app.models import CollegeRegistration
from app.services.college_registration_service import (
    CollegeRegistrationError,
    approve_college_registration,
    reject_college_registration,
)


@bp.route("/")
@platform_super_admin_required
def dashboard():
    pending_applications = (
        CollegeRegistration.query
        .filter_by(status="pending")
        .order_by(CollegeRegistration.created_at.desc())
        .all()
    )

    return render_template(
        "platform_super_admin/dashboard.html",
        pending_applications=pending_applications,
    )


@bp.route("/registrations/<int:application_id>/approve", methods=["POST"])
@platform_super_admin_required
def approve_registration(application_id):
    try:
        approve_college_registration(
            application_id=application_id,
            reviewer_id=current_user.id,
        )
    except CollegeRegistrationError as exc:
        flash(str(exc), "danger")
    else:
        flash("College registration approved successfully.", "success")

    return redirect(url_for("platform_super_admin.dashboard"))


@bp.route("/registrations/<int:application_id>/reject", methods=["POST"])
@platform_super_admin_required
def reject_registration(application_id):
    review_note = request.form.get("review_note", "").strip() or None

    try:
        reject_college_registration(
            application_id=application_id,
            reviewer_id=current_user.id,
            note=review_note,
        )
    except CollegeRegistrationError as exc:
        flash(str(exc), "danger")
    else:
        flash("College registration rejected.", "success")

    return redirect(url_for("platform_super_admin.dashboard"))
