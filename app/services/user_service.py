"""Create Admin, Teacher and Student accounts safely.

All validation and password hashing happens here and in the models, so the
command-line script and (later) the admin web pages share the same rules.
"""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.student import Student, normalize_roll_number
from app.models.teacher import Teacher, normalize_teacher_id
from app.models.user import Role, User, normalize_email, normalize_username


class UserCreationError(ValueError):
    """Raised when an account cannot be created (for example a duplicate)."""


def _exists(column, value):
    return db.session.query(column).filter(column == value).first() is not None


def _check_email_free(email):
    if email and _exists(User.email, email):
        raise UserCreationError("That email address is already in use.")


def _save(*objects):
    db.session.add_all(objects)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise UserCreationError(
            "An account with those details already exists."
        ) from exc


def create_admin(username, password, full_name, email=None):
    username = normalize_username(username)
    if username is None:
        raise ValueError("Username is required for an admin.")
    email = normalize_email(email)
    if _exists(User.username, username):
        raise UserCreationError("That username is already taken.")
    _check_email_free(email)

    user = User(role=Role.ADMIN, username=username, email=email, full_name=full_name)
    user.set_password(password)
    _save(user)
    return user


def create_teacher(teacher_id, password, full_name, email=None, department=None):
    teacher_id = normalize_teacher_id(teacher_id)
    email = normalize_email(email)
    if _exists(Teacher.teacher_id, teacher_id):
        raise UserCreationError("That teacher ID is already registered.")
    _check_email_free(email)

    user = User(role=Role.TEACHER, email=email, full_name=full_name)
    user.set_password(password)
    teacher = Teacher(user=user, teacher_id=teacher_id, department=department)
    _save(user, teacher)
    return user


def create_student(roll_number, password, full_name, email=None):
    roll_number = normalize_roll_number(roll_number)
    email = normalize_email(email)
    if _exists(Student.roll_number, roll_number):
        raise UserCreationError("That roll number is already registered.")
    _check_email_free(email)

    user = User(role=Role.STUDENT, email=email, full_name=full_name)
    user.set_password(password)
    student = Student(user=user, roll_number=roll_number)
    _save(user, student)
    return user
def create_platform_super_admin(username, password, full_name, email=None):
    """Create a platform-level super admin account."""
    username = normalize_username(username)

    if username is None:
        raise ValueError("Username is required for a platform super admin.")

    email = normalize_email(email)

    if _exists(User.username, username):
        raise UserCreationError("That username is already taken.")

    _check_email_free(email)

    user = User(
        role=Role.PLATFORM_SUPER_ADMIN,
        username=username,
        email=email,
        full_name=full_name,
    )
    user.set_password(password)
    _save(user)

    return user