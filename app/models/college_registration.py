
"""Pending college registration applications."""

from app.extensions import db
from app.models.user import utcnow


class CollegeRegistration(db.Model):
    __tablename__ = "college_registrations"

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_college_registrations_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    # College information
    college_name = db.Column(db.String(180), nullable=False)
    institution_type = db.Column(db.String(80))
    affiliation = db.Column(db.String(180))
    college_email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30))
    address = db.Column(db.String(255))
    website = db.Column(db.String(255))

    # Primary college administrator information
    admin_username = db.Column(db.String(64), nullable=False)
    admin_full_name = db.Column(db.String(120), nullable=False)
    admin_email = db.Column(db.String(120), nullable=False)
    admin_password_hash = db.Column(db.String(255), nullable=False)

    # Review information
    status = db.Column(
        db.String(20), nullable=False, default="pending"
    )
    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at = db.Column(db.DateTime)
    review_note = db.Column(db.String(500))

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )
