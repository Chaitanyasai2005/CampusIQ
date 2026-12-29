"""User model: ONE table for Admin, Teacher and Student accounts."""
import re
from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class Role:
    """Allowed user roles."""
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"
    PLATFORM_SUPER_ADMIN = "platform_super_admin"
    COLLEGE_ADMIN = "college_admin"
    ALL = (ADMIN, TEACHER, STUDENT, PLATFORM_SUPER_ADMIN,  COLLEGE_ADMIN,)


def utcnow():
    """Current UTC time as a naive datetime (the form MySQL DATETIME stores)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,64}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def normalize_username(value):
    """Lower-case and check a username. Blank becomes None."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Username must be text.")
    value = value.strip().lower()
    if not value:
        return None
    if not USERNAME_RE.match(value):
        raise ValueError(
            "Username must be 3-64 characters: letters, digits, dot, "
            "underscore or hyphen."
        )
    return value


def normalize_email(value):
    """Lower-case and check an email address. Blank becomes None."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Email must be text.")
    value = value.strip().lower()
    if not value:
        return None
    if len(value) > 120 or not EMAIL_RE.match(value):
        raise ValueError("Please enter a valid email address.")
    return value


def validate_password_strength(password):
    """Simple policy: 8-128 characters with at least one letter and one digit."""
    if not isinstance(password, str):
        raise ValueError("Password must be text.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters.")
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError("Password must contain at least one letter and one digit.")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('admin', 'teacher', 'student',  'platform_super_admin',  'college_admin')", name="ck_users_role"
        ),
        # Admins log in with a username, so an admin must have one.
        db.CheckConstraint(
            "role <> 'admin' OR username IS NOT NULL",
            name="ck_users_admin_has_username",
        ),
        db.CheckConstraint(
            "role <> 'platform_super_admin' OR username IS NOT NULL",
            name="ck_users_platform_super_admin_has_username",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(20), nullable=False, index=True)
    username = db.Column(db.String(64), unique=True, nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )
    last_login_at = db.Column(db.DateTime, nullable=True)

    # One-to-one profiles. Deleting a user also deletes their profile.
    teacher_profile = db.relationship(
        "Teacher", back_populates="user", uselist=False,
        cascade="all, delete-orphan",
    )
    student_profile = db.relationship(
        "Student", back_populates="user", uselist=False,
        cascade="all, delete-orphan",
    )

    # ---- validation -------------------------------------------------
    @validates("role")
    def _validate_role(self, key, value):
        if value not in Role.ALL:
            raise ValueError(f"Role must be one of: {', '.join(Role.ALL)}.")
        return value

    @validates("username")
    def _validate_username(self, key, value):
        return normalize_username(value)

    @validates("email")
    def _validate_email(self, key, value):
        return normalize_email(value)

    @validates("full_name")
    def _validate_full_name(self, key, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Full name is required.")
        value = " ".join(value.split())
        if len(value) > 120:
            raise ValueError("Full name must be at most 120 characters.")
        return value

    # ---- passwords (never stored in plain text) ---------------------
    @property
    def password(self):
        raise AttributeError("Passwords are write-only and cannot be read.")

    def set_password(self, raw_password):
        validate_password_strength(raw_password)
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        if not self.password_hash or not isinstance(raw_password, str):
            return False
        return check_password_hash(self.password_hash, raw_password)
    # ---- convenience ------------------------------------------------
    @property
    def is_admin(self):
        return self.role == Role.ADMIN

    @property
    def is_teacher(self):
        return self.role == Role.TEACHER

    @property
    def is_student(self):
        return self.role == Role.STUDENT

    def __repr__(self):
        return f"<User id={self.id} role={self.role}>"
    @property
    def is_platform_super_admin(self):
     return self.role == Role.PLATFORM_SUPER_ADMIN
