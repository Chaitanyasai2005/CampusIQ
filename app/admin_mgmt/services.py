"""Business logic for Teacher / Student / Subject management (no Flask request code here)."""
from sqlalchemy import func

from .compat import (Student, Teacher, User, coerce_value, create_student, create_teacher, db,
                     find_attr, get_active, get_user, set_active, set_user_password)
from .models import Subject, TeacherSubject

# (canonical field, label, required, html input type)
# Teachers and students log in with their Teacher ID / Roll Number and have no username,
# and their email is optional - exactly as in your existing models.
KINDS = {
    "teachers": {
        "model": Teacher, "role": "teacher", "singular": "Teacher", "plural": "Teachers",
        "id_field": "employee_id",
        "fields": [("full_name", "Full name", True, "text"),
                   ("employee_id", "Teacher ID", True, "text"),
                   ("email", "Email", False, "email"),
                   ("department", "Department", False, "text"),
                   ("phone", "Phone", False, "text")],
        "columns": ["full_name", "employee_id", "email", "department"],
    },
    "students": {
        "model": Student, "role": "student", "singular": "Student", "plural": "Students",
        "id_field": "roll_number",
        "fields": [("full_name", "Full name", True, "text"),
                   ("roll_number", "Roll number", True, "text"),
                   ("email", "Email", False, "email"),
                   ("department", "Course / Department", False, "text"),
                   ("phone", "Phone", False, "text"),
                   ("semester", "Semester", False, "number")],
        "columns": ["full_name", "roll_number", "email", "semester"],
    },
}
LABELS = {f[0]: f[1] for cfg in KINDS.values() for f in cfg["fields"]}


def label(kind, canon):
    """Field label for this kind (e.g. 'Department' for teachers, 'Course / Department' for students)."""
    return {f[0]: f[1] for f in KINDS[kind]["fields"]}.get(canon, canon)

PER_PAGE = 20
PREFER_USER = {"email", "full_name"}

DEFAULT_SUBJECTS = [
    ("JAVA", "Java", "Core and advanced Java programming"),
    ("PYTHON", "Python", "Python programming and scripting"),
    ("ML", "Machine Learning", "Supervised and unsupervised learning"),
    ("AI", "Artificial Intelligence", "Search, knowledge representation and agents"),
    ("WEB", "Web Technology", "HTML, CSS, JavaScript and web frameworks"),
]


# ---------------------------------------------------------------- field access
def _order(canon, profile_cls):
    return (User, profile_cls) if canon in PREFER_USER else (profile_cls, User)


def owner(canon, profile_cls):
    for model in _order(canon, profile_cls):
        attr = find_attr(model, canon)
        if attr:
            return model, attr
    return None, None


def visible_fields(kind):
    cfg = KINDS[kind]
    return [f for f in cfg["fields"] if owner(f[0], cfg["model"])[0] is not None]


def read(canon, profile, user):
    for obj in ((user, profile) if canon in PREFER_USER else (profile, user)):
        attr = find_attr(type(obj), canon)
        if attr:
            value = getattr(obj, attr)
            return "" if value is None else str(value)
    return ""


def write(canon, value, profile, user):
    for obj in ((user, profile) if canon in PREFER_USER else (profile, user)):
        attr = find_attr(type(obj), canon)
        if attr:
            setattr(obj, attr, coerce_value(type(obj), attr, value))
            return True
    return False


def person_values(kind, profile, user):
    return {f[0]: read(f[0], profile, user) for f in visible_fields(kind)}


def is_active(user):
    state = get_active(user)
    return True if state is None else state


# ----------------------------------------------------------------- uniqueness
def unique_errors(kind, data, exclude_profile_id=None, exclude_user_id=None):
    cfg = KINDS[kind]
    errors = {}
    for canon in ("email", cfg["id_field"]):
        value = data.get(canon)
        if not value:
            continue
        model, attr = owner(canon, cfg["model"])
        if model is None:
            continue
        query = db.session.query(model).filter(func.lower(getattr(model, attr)) == value.lower())
        if model is User and exclude_user_id is not None:
            query = query.filter(User.id != exclude_user_id)
        elif model is not User and exclude_profile_id is not None:
            query = query.filter(model.id != exclude_profile_id)
        if query.first() is not None:
            errors[canon] = f"This {label(kind, canon).lower()} is already in use."
    return errors


# ------------------------------------------------------------------- people
def display_name(profile, user):
    """Full name, falling back to the Teacher ID / Roll number."""
    return (read("full_name", profile, user) or read("employee_id", profile, user)
            or read("roll_number", profile, user))


def create_person(kind, data, password):
    """
    Create a Teacher or Student through YOUR user_service functions, so hashing, validation,
    normalisation and duplicate checks are exactly the ones your CLI scripts and tests use.
    Raises ValueError (incl. UserCreationError) with a readable message on bad input.
    """
    email = data.get("email") or None
    if kind == "teachers":
        user = create_teacher(data["employee_id"], password, data["full_name"], email=email,
                              department=data.get("department") or None)
        return user.teacher_profile
    user = create_student(data["roll_number"], password, data["full_name"], email=email)
    return user.student_profile


def update_person(kind, profile, user, data, password=""):
    try:
        for canon, value in data.items():
            write(canon, value, profile, user)
        if password:
            set_user_password(user, password)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def set_status(profile, user, active):
    """Activate/deactivate login. Returns False if the User model has no active flag."""
    if not set_active(user, active):
        return False
    set_active(profile, active)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return True


def list_people(kind, q="", status="all"):
    cfg = KINDS[kind]
    model = cfg["model"]
    profiles = db.session.query(model).order_by(model.id).all()
    ids = [p.user_id for p in profiles]
    users = {u.id: u for u in db.session.query(User).filter(User.id.in_(ids)).all()} if ids else {}
    subjects = teacher_subject_names([p.id for p in profiles]) if kind == "teachers" else {}
    q = q.lower()
    rows = []
    for p in profiles:
        user = users.get(p.user_id)
        if user is None:
            continue
        values = person_values(kind, p, user)
        active = is_active(user)
        if status == "active" and not active:
            continue
        if status == "inactive" and active:
            continue
        if q and q not in " ".join(values.values()).lower():
            continue
        rows.append({"id": p.id, "cells": values, "active": active, "subjects": subjects.get(p.id, [])})
    return rows


# ----------------------------------------------------------------- subjects
def seed_default_subjects():
    """Idempotent: creates the five default subjects if missing. Returns number created."""
    created = 0
    for code, name, desc in DEFAULT_SUBJECTS:
        exists = db.session.query(Subject).filter(
            (func.lower(Subject.name) == name.lower()) | (func.lower(Subject.code) == code.lower())).first()
        if not exists:
            db.session.add(Subject(code=code, name=name, description=desc, is_active=True))
            created += 1
    db.session.commit()
    return created


def subject_unique_errors(name, code, exclude_id=None):
    errors = {}
    for field, col, value in (("name", Subject.name, name), ("code", Subject.code, code)):
        query = db.session.query(Subject).filter(func.lower(col) == value.lower())
        if exclude_id is not None:
            query = query.filter(Subject.id != exclude_id)
        if query.first():
            errors[field] = f"A subject with this {field} already exists."
    return errors


def teacher_subject_names(teacher_ids):
    if not teacher_ids:
        return {}
    rows = (db.session.query(TeacherSubject.teacher_id, Subject.name)
            .join(Subject, Subject.id == TeacherSubject.subject_id)
            .filter(TeacherSubject.teacher_id.in_(teacher_ids))
            .order_by(Subject.name).all())
    result = {}
    for teacher_id, name in rows:
        result.setdefault(teacher_id, []).append(name)
    return result


def assigned_subject_ids(teacher_id):
    rows = db.session.query(TeacherSubject.subject_id).filter_by(teacher_id=teacher_id).all()
    return {r[0] for r in rows}


def set_assignments(teacher_id, requested_ids):
    """
    Make the teacher's subject set equal to requested_ids.
    Only active subjects (or ones already assigned) are allowed. Returns (added, removed).
    Raises ValueError for unknown / not-allowed ids.
    """
    current = assigned_subject_ids(teacher_id)
    active_ids = {s.id for s in db.session.query(Subject).filter_by(is_active=True).all()}
    allowed = active_ids | current
    requested = set(requested_ids)
    if not requested <= allowed:
        raise ValueError("One or more selected subjects are invalid or inactive.")
    to_add, to_remove = requested - current, current - requested
    try:
        if to_remove:
            db.session.query(TeacherSubject).filter(
                TeacherSubject.teacher_id == teacher_id,
                TeacherSubject.subject_id.in_(to_remove)).delete(synchronize_session=False)
        for sid in to_add:
            db.session.add(TeacherSubject(teacher_id=teacher_id, subject_id=sid))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return len(to_add), len(to_remove)
