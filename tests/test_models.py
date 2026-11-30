import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Role, Student, Teacher, User
from app.models.student import normalize_roll_number
from app.models.teacher import normalize_teacher_id
from app.models.user import validate_password_strength
from app.services.user_service import (
    UserCreationError,
    create_admin,
    create_student,
    create_teacher,
)

GOOD = "Sample-Pass-123"  # synthetic test password


# ---------- password hashing ----------
def test_password_is_hashed_not_plain(app):
    user = create_admin("admin.one", GOOD, "Admin One")
    assert user.password_hash != GOOD
    assert GOOD not in user.password_hash
    assert user.check_password(GOOD) is True
    assert user.check_password("Wrong-Pass-123") is False


def test_same_password_gives_different_hashes(app):
    a = create_admin("admin.one", GOOD, "Admin One")
    b = create_admin("admin.two", GOOD, "Admin Two")
    assert a.password_hash != b.password_hash


def test_password_cannot_be_read(app):
    user = create_admin("admin.one", GOOD, "Admin One")
    with pytest.raises(AttributeError):
        user.password


@pytest.mark.parametrize("bad", ["short1", "onlyletters", "12345678", "", None])
def test_weak_passwords_rejected(bad):
    with pytest.raises(ValueError):
        validate_password_strength(bad)


# ---------- user validation ----------
def test_invalid_role_rejected(app):
    with pytest.raises(ValueError):
        User(role="hacker", full_name="X")


def test_admin_without_username_blocked_by_database(app):
    user = User(role=Role.ADMIN, full_name="No Username")
    user.set_password(GOOD)
    db.session.add(user)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_username_and_email_are_normalised(app):
    user = create_admin("  Admin.One ", GOOD, "Admin   One", "Admin@Example.TEST")
    assert user.username == "admin.one"
    assert user.email == "admin@example.test"
    assert user.full_name == "Admin One"


def test_invalid_email_and_blank_name_rejected(app):
    with pytest.raises(ValueError):
        create_admin("admin.one", GOOD, "Admin One", "not-an-email")
    with pytest.raises(ValueError):
        create_admin("admin.one", GOOD, "   ")


def test_duplicate_username_rejected(app):
    create_admin("admin.one", GOOD, "Admin One")
    with pytest.raises(UserCreationError):
        create_admin("ADMIN.ONE", GOOD, "Someone Else")


def test_new_user_defaults_and_timestamps(app):
    user = create_admin("admin.one", GOOD, "Admin One")
    assert user.is_active is True
    assert user.is_admin and not user.is_teacher and not user.is_student
    assert user.created_at is not None and user.updated_at is not None
    assert user.last_login_at is None
    assert user.teacher_profile is None and user.student_profile is None


# ---------- teachers ----------
def test_create_teacher_links_user_and_profile(app):
    user = create_teacher("t-001", GOOD, "Teacher One", department="MCA")
    teacher = user.teacher_profile
    assert user.role == Role.TEACHER and user.username is None
    assert teacher.teacher_id == "T-001"
    assert teacher.user is user
    assert teacher.department == "MCA"
    assert Teacher.query.count() == 1


def test_duplicate_teacher_id_rejected(app):
    create_teacher("T001", GOOD, "Teacher One")
    with pytest.raises(UserCreationError):
        create_teacher("t001", GOOD, "Teacher Two")


def test_invalid_teacher_id_rejected():
    with pytest.raises(ValueError):
        normalize_teacher_id("a b")


# ---------- students ----------
def test_create_student_normalises_roll_number(app):
    user = create_student(" 25ffmca006 ", GOOD, "Student One")
    assert user.student_profile.roll_number == "25FFMCA006"
    assert user.student_profile.user is user
    assert user.role == Role.STUDENT


def test_duplicate_roll_number_rejected(app):
    create_student("25FFMCA006", GOOD, "Student One")
    with pytest.raises(UserCreationError):
        create_student("25ffmca006", GOOD, "Student Two")


@pytest.mark.parametrize("bad", ["25FF MCA006", "A1", "", None, "25FF-MCA006"])
def test_invalid_roll_number_rejected(bad):
    with pytest.raises(ValueError):
        normalize_roll_number(bad)


# ---------- relationships ----------
def test_profile_must_match_user_role(app):
    admin = create_admin("admin.one", GOOD, "Admin One")
    with pytest.raises(ValueError):
        Teacher(user=admin, teacher_id="T999")
    with pytest.raises(ValueError):
        Student(user=admin, roll_number="25FFMCA999")


def test_only_one_profile_per_user(app):
    user = create_student("25FFMCA006", GOOD, "Student One")
    db.session.add(Student(user_id=user.id, roll_number="25FFMCA007"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_deleting_user_deletes_profile(app):
    user = create_student("25FFMCA006", GOOD, "Student One")
    db.session.delete(user)
    db.session.commit()
    assert Student.query.count() == 0
    assert User.query.count() == 0
