
"""CampusIQ multi-college foundation models."""

from app.extensions import db
from app.models.user import utcnow


class College(db.Model):
    __tablename__ = "colleges"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'suspended')",
            name="ck_colleges_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(100), nullable=False, unique=True)
    institution_type = db.Column(db.String(80))
    affiliation = db.Column(db.String(180))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    address = db.Column(db.String(255))
    website = db.Column(db.String(255))
    logo_url = db.Column(db.String(500))

    status = db.Column(db.String(20), nullable=False, default="pending")
    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )


class CollegeMembership(db.Model):
    __tablename__ = "college_memberships"
    __table_args__ = (
        db.UniqueConstraint(
            "user_id", "college_id", name="uq_college_membership_user_college"
        ),
        db.CheckConstraint(
            "role IN ('college_admin', 'hod', 'teacher', 'student')",
            name="ck_college_membership_role",
        ),
        db.CheckConstraint(
            "status IN ('active', 'invited', 'suspended')",
            name="ck_college_membership_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    college_id = db.Column(
        db.Integer, db.ForeignKey("colleges.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    role = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)


class CollegeSettings(db.Model):
    __tablename__ = "college_settings"
    __table_args__ = (
        db.UniqueConstraint(
            "college_id", "setting_key", name="uq_college_setting_key"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(
        db.Integer, db.ForeignKey("colleges.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    setting_key = db.Column(db.String(100), nullable=False)
    setting_value = db.Column(db.JSON, nullable=False)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )
