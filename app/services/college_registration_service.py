
"""Services for public college registration and application review."""

import re

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import College, CollegeRegistration, User
from app.models.college import CollegeMembership
from app.models.user import (
    Role,
    normalize_email,
    normalize_username,
    utcnow,
    validate_password_strength,
)


class CollegeRegistrationError(ValueError):
    """Raised when a college application cannot be submitted or reviewed."""


def submit_college_registration(data):
    """Save a pending application without creating an account."""

    college_name = " ".join(data["college_name"].split())
    college_email = normalize_email(data["college_email"])
    admin_username = normalize_username(data["admin_username"])
    admin_email = normalize_email(data["admin_email"])
    admin_full_name = " ".join(data["admin_full_name"].split())
    password = data["password"]

    validate_password_strength(password)

    if not admin_username:
        raise CollegeRegistrationError("Administrator username is required.")

    if not admin_email:
        raise CollegeRegistrationError("Administrator email is required.")

    if not admin_full_name:
        raise CollegeRegistrationError("Administrator full name is required.")

    existing_college = College.query.filter(
        func.lower(College.name) == college_name.lower()
    ).first()

    existing_application = CollegeRegistration.query.filter(
        func.lower(CollegeRegistration.college_name) == college_name.lower(),
        CollegeRegistration.status == "pending",
    ).first()

    if existing_college or existing_application:
        raise CollegeRegistrationError(
            "This college is already registered or has a pending application."
        )

    if User.query.filter_by(username=admin_username).first():
        raise CollegeRegistrationError(
            "This administrator username is already in use."
        )

    if User.query.filter_by(email=admin_email).first():
        raise CollegeRegistrationError(
            "This administrator email is already in use."
        )

    pending_admin = CollegeRegistration.query.filter(
        CollegeRegistration.status == "pending",
        (
            (CollegeRegistration.admin_username == admin_username)
            | (CollegeRegistration.admin_email == admin_email)
        ),
    ).first()

    if pending_admin:
        raise CollegeRegistrationError(
            "This administrator username or email is already in a pending application."
        )

    application = CollegeRegistration(
        college_name=college_name,
        institution_type=data.get("institution_type") or None,
        affiliation=data.get("affiliation") or None,
        college_email=college_email,
        phone=data.get("phone") or None,
        address=data.get("address") or None,
        website=data.get("website") or None,
        admin_username=admin_username,
        admin_full_name=admin_full_name,
        admin_email=admin_email,
        admin_password_hash=generate_password_hash(password),
        status="pending",
    )

    db.session.add(application)

    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CollegeRegistrationError(
            "The application could not be saved because of a conflicting record."
        ) from exc

    return application


def _make_unique_slug(college_name):
    """Create a unique URL-friendly college slug."""

    base_slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        college_name.lower(),
    ).strip("-")

    if not base_slug:
        base_slug = "college"

    slug = base_slug
    suffix = 2

    while College.query.filter_by(slug=slug).first():
        slug = f"{base_slug}-{suffix}"
        suffix += 1

    return slug


def approve_college_registration(application_id, reviewer_id):
    """Approve an application and create its college admin account."""

    application = db.session.get(CollegeRegistration, application_id)

    if application is None:
        raise CollegeRegistrationError("Registration application not found.")

    if application.status != "pending":
        raise CollegeRegistrationError(
            "This application has already been reviewed."
        )

    if User.query.filter_by(username=application.admin_username).first():
        raise CollegeRegistrationError(
            "The administrator username is already in use."
        )

    if User.query.filter_by(email=application.admin_email).first():
        raise CollegeRegistrationError(
            "The administrator email is already in use."
        )

    if College.query.filter(
        func.lower(College.name) == application.college_name.lower()
    ).first():
        raise CollegeRegistrationError(
            "A college with this name already exists."
        )

    try:
        college = College(
            name=application.college_name,
            slug=_make_unique_slug(application.college_name),
            institution_type=application.institution_type,
            affiliation=application.affiliation,
            email=application.college_email,
            phone=application.phone,
            address=application.address,
            website=application.website,
            status="approved",
            reviewed_by=reviewer_id,
            reviewed_at=utcnow(),
        )

        admin = User(
            role=Role.COLLEGE_ADMIN,
            username=application.admin_username,
            email=application.admin_email,
            full_name=application.admin_full_name,
            password_hash=application.admin_password_hash,
        )

        db.session.add_all([college, admin])
        db.session.flush()

        membership = CollegeMembership(
            user_id=admin.id,
            college_id=college.id,
            role="college_admin",
            status="active",
        )

        db.session.add(membership)

        application.status = "approved"
        application.reviewed_by = reviewer_id
        application.reviewed_at = utcnow()
        application.review_note = "Approved."

        db.session.commit()

    except IntegrityError as exc:
        db.session.rollback()
        raise CollegeRegistrationError(
            "Approval failed because some details conflict with an existing record."
        ) from exc
    except Exception:
        db.session.rollback()
        raise

    return college, admin


def reject_college_registration(application_id, reviewer_id, note=None):
    """Reject a pending college registration application."""

    application = db.session.get(CollegeRegistration, application_id)

    if application is None:
        raise CollegeRegistrationError("Registration application not found.")

    if application.status != "pending":
        raise CollegeRegistrationError(
            "This application has already been reviewed."
        )

    note = (note or "Rejected.").strip()

    if len(note) > 500:
        raise CollegeRegistrationError(
            "Review note must be 500 characters or fewer."
        )

    application.status = "rejected"
    application.reviewed_by = reviewer_id
    application.reviewed_at = utcnow()
    application.review_note = note or "Rejected."

    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise CollegeRegistrationError(
            "The application could not be rejected."
        ) from exc

    return application
