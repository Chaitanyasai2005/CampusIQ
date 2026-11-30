"""
compat.py - the single place where Stage D touches YOUR existing project code.

Imports are explicit and verified against the project layout:
  app/extensions.py      -> db
  app/models/            -> User, Teacher, Student (+ their own normalizers)
  app/services/user_service.py -> create_teacher / create_student / UserCreationError

Stage D re-uses your existing validation and account-creation rules instead of
re-implementing (and possibly weakening) them.
"""
from functools import lru_cache

from sqlalchemy import inspect as sa_inspect

from app.extensions import db
from app.models import Student, Teacher, User
from app.models.student import normalize_roll_number  # noqa: F401  (re-exported)
from app.models.teacher import normalize_teacher_id  # noqa: F401
from app.models.user import (  # noqa: F401
    normalize_email,
    utcnow,
    validate_password_strength,
)
from app.services.user_service import (  # noqa: F401
    UserCreationError,
    create_student,
    create_teacher,
)

# --------------------------------------------------------------------------
# Field-name mapping: Stage D canonical name -> real attribute on your models
#   employee_id -> Teacher.teacher_id      roll_number -> Student.roll_number
#   full_name / email / is_active -> User   department -> Teacher.department
# Fields your models do not have (phone, semester, ...) are hidden automatically.
# --------------------------------------------------------------------------
ALIASES = {
    "full_name": ("full_name",),
    "email": ("email",),
    "phone": ("phone", "phone_number"),
    "department": ("department",),
    "employee_id": ("teacher_id",),
    "roll_number": ("roll_number",),
    "semester": ("semester", "current_semester"),
}
ACTIVE_ATTRS = ("is_active",)


@lru_cache(maxsize=None)
def column_names(model):
    return frozenset(a.key for a in sa_inspect(model).column_attrs)


def find_attr(model, canonical):
    """Return the real attribute name on `model` for a canonical field, or None."""
    names = column_names(model)
    for alias in ALIASES.get(canonical, (canonical,)):
        if alias in names:
            return alias
    return None


def coerce_value(model, attr, value):
    """Blank text -> NULL for nullable columns (e.g. optional email/department)."""
    col = sa_inspect(model).column_attrs[attr].columns[0]
    if value in ("", None):
        return None if col.nullable else ""
    try:
        py_type = col.type.python_type
    except NotImplementedError:
        return value
    return int(value) if py_type is int else value


# --------------------------------------------------------------------------
# Active flag, roles, user lookup
# --------------------------------------------------------------------------
def active_attr(model):
    names = column_names(model)
    for attr in ACTIVE_ATTRS:
        if attr in names:
            return attr
    return None


def get_active(obj):
    """True/False, or None if the model has no active-flag column."""
    attr = active_attr(type(obj))
    return None if attr is None else bool(getattr(obj, attr))


def set_active(obj, value):
    attr = active_attr(type(obj))
    if attr is None:
        return False
    setattr(obj, attr, bool(value))
    return True


def has_role(user, role):
    """Same rule as your app.auth.decorators.role_required."""
    return getattr(user, "role", None) == role


def set_user_password(user, password):
    user.set_password(password)  # your model validates strength and hashes


def get_user(profile):
    """The User that belongs to a Teacher/Student row."""
    return profile.user
