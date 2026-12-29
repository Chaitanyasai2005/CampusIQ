"""
Stage D integration tests: Admin guard, CSRF, Teacher/Student/Subject management, assignments.

They use YOUR existing fixtures (tests/conftest.py):
  * web_app / client  - fresh in-memory SQLite DB per test (never MySQL), no outer app context
  * login_as(client, role) - the REAL login flow (so Flask-Login "strong" session protection,
    deactivation checks etc. are exercised, nothing is faked)
CSRF is disabled by web_app (like your other tests); the CSRF tests below turn it back on.
Test data obeys your real validation rules (e.g. roll numbers like SD25MCA001).
"""
import re

import pytest

from app.admin_mgmt import services as S
from app.admin_mgmt.models import Subject, TeacherSubject
from app.extensions import db
from app.models import Student, Teacher, User
from tests.conftest import (ADMIN_EMAIL, PASSWORD, STUDENT_ROLL, TEACHER_ID, login,
                            login_as)

NEW_TEACHER_ID = "SDTEACH01"
NEW_ROLL = "SD25MCA001"

ADMIN_PAGES = ["/admin/manage", "/admin/teachers", "/admin/teachers/add", "/admin/students",
               "/admin/students/add", "/admin/subjects", "/admin/subjects/add", "/admin/assignments"]


# ------------------------------------------------------------------ helpers
@pytest.fixture
def admin(web_app):
    """A test client logged in as the synthetic admin through the real login view."""
    client = web_app.test_client()
    login_as(client, "admin")
    return client


def teacher_pk(app, teacher_id=TEACHER_ID):
    with app.app_context():
        return Teacher.query.filter_by(teacher_id=teacher_id).one().id


def student_pk(app, roll=STUDENT_ROLL):
    with app.app_context():
        return Student.query.filter_by(roll_number=roll).one().id


def make_subject(app, code, name, active=True):
    with app.app_context():
        subject = Subject(code=code, name=name, is_active=active)
        db.session.add(subject)
        db.session.commit()
        return subject.id


def assigned(app, tid):
    with app.app_context():
        return S.assigned_subject_ids(tid)


def teacher_form(**over):
    data = {"full_name": "Sd New Teacher", "employee_id": NEW_TEACHER_ID,
            "email": "sd.teacher@example.test", "department": "MCA", "password": PASSWORD}
    data.update(over)
    return data


def student_form(**over):
    data = {"full_name": "Sd New Student", "roll_number": NEW_ROLL,
            "email": "sd.student@example.test", "password": PASSWORD}
    data.update(over)
    return data


def can_login(app, role, identifier, password=PASSWORD):
    """True if the real login view accepts these credentials (302 redirect to dashboard)."""
    return login(app.test_client(), role, identifier, password).status_code == 302


# --------------------------------------------------------------- role guard
@pytest.mark.parametrize("url", ADMIN_PAGES)
def test_anonymous_is_redirected_to_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


@pytest.mark.parametrize("role", ["teacher", "student"])
@pytest.mark.parametrize("url", ADMIN_PAGES)
def test_non_admin_gets_403(client, role, url):
    login_as(client, role)
    response = client.get(url)
    assert response.status_code == 403
    assert b"Access denied" in response.data


@pytest.mark.parametrize("url", ADMIN_PAGES)
def test_admin_can_open_pages(admin, url):
    response = admin.get(url)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"


def test_admin_can_open_detail_edit_and_assignment_pages(web_app, admin):
    tid, sid = teacher_pk(web_app), student_pk(web_app)
    for url in (f"/admin/teachers/{tid}", f"/admin/teachers/{tid}/edit", f"/admin/teachers/{tid}/subjects",
                f"/admin/students/{sid}", f"/admin/students/{sid}/edit"):
        assert admin.get(url).status_code == 200, url


@pytest.mark.parametrize("role", ["teacher", "student"])
def test_non_admin_cannot_post(web_app, client, role):
    login_as(client, role)
    assert client.post("/admin/subjects/add", data={"code": "SDT1", "name": "Nope"}).status_code == 403
    assert client.post(f"/admin/teachers/{teacher_pk(web_app)}/toggle").status_code == 403
    with web_app.app_context():
        assert Subject.query.count() == 0


def test_anonymous_post_is_redirected_and_changes_nothing(web_app, client):
    response = client.post("/admin/subjects/add", data={"code": "SDT1", "name": "Nope"})
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]
    with web_app.app_context():
        assert Subject.query.count() == 0


def test_existing_admin_dashboard_still_works(admin):
    assert admin.get("/admin/").status_code == 200


# --------------------------------------------------------------------- CSRF
def test_post_without_csrf_token_is_rejected(web_app, admin):
    web_app.config["WTF_CSRF_ENABLED"] = True
    response = admin.post("/admin/subjects/add", data={"code": "SDT1", "name": "Sd Subject"})
    assert response.status_code == 400
    with web_app.app_context():
        assert Subject.query.filter_by(code="SDT1").first() is None


def test_post_with_valid_csrf_token_is_accepted(web_app, admin):
    web_app.config["WTF_CSRF_ENABLED"] = True
    page = admin.get("/admin/subjects/add").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
    response = admin.post("/admin/subjects/add", data={"code": "SDT1", "name": "Sd Subject", "csrf_token": token})
    assert response.status_code == 302
    with web_app.app_context():
        assert Subject.query.filter_by(code="SDT1").first() is not None


def test_every_stage_d_form_carries_a_csrf_token(web_app, admin):
    web_app.config["WTF_CSRF_ENABLED"] = True
    tid = teacher_pk(web_app)
    for url in ("/admin/teachers/add", "/admin/students/add", "/admin/subjects/add",
                f"/admin/teachers/{tid}/subjects", "/admin/teachers"):
        assert 'name="csrf_token"' in admin.get(url).get_data(as_text=True), url


# ------------------------------------------------------- teachers / students
def test_add_teacher_success_and_teacher_can_log_in(web_app, admin):
    response = admin.post("/admin/teachers/add", data=teacher_form())
    assert response.status_code == 302
    page = admin.get("/admin/teachers").get_data(as_text=True)
    assert NEW_TEACHER_ID in page and "Sd New Teacher" in page
    assert can_login(web_app, "teacher", NEW_TEACHER_ID)


def test_add_student_success_and_student_can_log_in(web_app, admin):
    response = admin.post("/admin/students/add", data=student_form())
    assert response.status_code == 302
    page = admin.get("/admin/students").get_data(as_text=True)
    assert NEW_ROLL in page and "Sd New Student" in page
    assert can_login(web_app, "student", NEW_ROLL)


def test_email_is_optional(web_app, admin):
    assert admin.post("/admin/students/add", data=student_form(email="")).status_code == 302
    with web_app.app_context():
        assert Student.query.filter_by(roll_number=NEW_ROLL).one().user.email is None


def test_password_is_stored_hashed(web_app, admin):
    admin.post("/admin/students/add", data=student_form())
    with web_app.app_context():
        user = Student.query.filter_by(roll_number=NEW_ROLL).one().user
        assert user.password_hash != PASSWORD and PASSWORD not in user.password_hash
        assert user.role == "student" and user.is_active is True


def test_validation_errors_on_teacher_form(web_app, admin):
    response = admin.post("/admin/teachers/add", data=teacher_form(
        full_name="", employee_id="x!", email="bad", password="weak"))
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for expected in ("Full name is required", "Teacher ID must be", "valid email address", "Password must"):
        assert expected in html, expected
    with web_app.app_context():
        assert Teacher.query.count() == 1  # only the seeded teacher


def test_existing_roll_number_rule_is_not_weakened(web_app, admin):
    for bad in ("SDT-R1", "MCA/001", "AB 12345", "SD1"):
        response = admin.post("/admin/students/add", data=student_form(roll_number=bad))
        assert response.status_code == 200, bad
        assert "Roll number must be" in response.get_data(as_text=True), bad
    with web_app.app_context():
        assert Student.query.count() == 2  # only the two seeded students


def test_duplicate_ids_and_email_rejected(web_app, admin):
    r1 = admin.post("/admin/teachers/add", data=teacher_form(employee_id=TEACHER_ID))
    r2 = admin.post("/admin/students/add", data=student_form(roll_number=STUDENT_ROLL.lower()))
    r3 = admin.post("/admin/students/add", data=student_form(email=ADMIN_EMAIL))
    for response in (r1, r2, r3):
        assert response.status_code == 200
        assert "already in use" in response.get_data(as_text=True)
    with web_app.app_context():
        assert Teacher.query.count() == 1 and Student.query.count() == 2


def test_edit_teacher_keeps_password_and_login(web_app, admin):
    pk = teacher_pk(web_app)
    data = teacher_form(full_name="Renamed Teacher", employee_id=TEACHER_ID, email="", department="Computer Science", password="")
    assert admin.post(f"/admin/teachers/{pk}/edit", data=data).status_code == 302
    page = admin.get(f"/admin/teachers/{pk}").get_data(as_text=True)
    assert "Renamed Teacher" in page and "Computer Science" in page
    assert can_login(web_app, "teacher", TEACHER_ID)  # old password still works


def test_edit_can_reset_password(web_app, admin):
    pk = student_pk(web_app)
    data = student_form(full_name="Student One", roll_number=STUDENT_ROLL, email="", password="Brand-New-Pass-9")
    assert admin.post(f"/admin/students/{pk}/edit", data=data).status_code == 302
    assert can_login(web_app, "student", STUDENT_ROLL, "Brand-New-Pass-9")
    assert not can_login(web_app, "student", STUDENT_ROLL, PASSWORD)


def test_edit_validation_errors(web_app, admin):
    pk = student_pk(web_app)
    response = admin.post(f"/admin/students/{pk}/edit",
                          data=student_form(roll_number="SDT-R1", password=""))
    assert response.status_code == 200 and "Roll number must be" in response.get_data(as_text=True)
    with web_app.app_context():
        assert db.session.get(Student, pk).roll_number == STUDENT_ROLL


def test_edit_cannot_steal_another_roll_number(web_app, admin):
    pk = student_pk(web_app)
    response = admin.post(f"/admin/students/{pk}/edit",
                          data=student_form(roll_number="25FFMCA007", password=""))
    assert response.status_code == 200 and "already in use" in response.get_data(as_text=True)


@pytest.mark.parametrize("kind,identifier,role", [("teachers", TEACHER_ID, "teacher"),
                                                  ("students", STUDENT_ROLL, "student")])
def test_toggle_deactivates_and_reactivates_login(web_app, admin, kind, identifier, role):
    pk = teacher_pk(web_app) if kind == "teachers" else student_pk(web_app)
    assert admin.post(f"/admin/{kind}/{pk}/toggle").status_code == 302
    response = login(web_app.test_client(), role, identifier)
    assert response.status_code == 200 and b"deactivated" in response.data  # your login view blocks it
    assert admin.post(f"/admin/{kind}/{pk}/toggle").status_code == 302
    assert can_login(web_app, role, identifier)


def test_toggle_requires_post(web_app, admin):
    assert admin.get(f"/admin/teachers/{teacher_pk(web_app)}/toggle").status_code == 405


def test_unknown_records_return_404(web_app, admin):
    for url in ("/admin/teachers/999999", "/admin/teachers/999999/edit", "/admin/students/999999",
                "/admin/students/999999/edit", "/admin/teachers/999999/subjects",
                "/admin/subjects/999999/edit"):
        assert admin.get(url).status_code == 404, url
    assert admin.post("/admin/students/999999/toggle").status_code == 404
    assert admin.post("/admin/subjects/999999/toggle").status_code == 404


def test_search_and_status_filter(web_app, admin):
    assert TEACHER_ID in admin.get("/admin/teachers", query_string={"q": "teacher one"}).get_data(as_text=True)
    assert TEACHER_ID not in admin.get("/admin/teachers", query_string={"q": "zzzznomatch"}).get_data(as_text=True)
    admin.post(f"/admin/teachers/{teacher_pk(web_app)}/toggle")
    assert TEACHER_ID not in admin.get("/admin/teachers?status=active").get_data(as_text=True)
    assert TEACHER_ID in admin.get("/admin/teachers?status=inactive").get_data(as_text=True)


def test_teacher_and_student_get_no_username(web_app, admin):
    """Your design: teachers/students log in by ID, so Stage D must not invent usernames."""
    admin.post("/admin/teachers/add", data=teacher_form())
    admin.post("/admin/students/add", data=student_form())
    with web_app.app_context():
        assert Teacher.query.filter_by(teacher_id=NEW_TEACHER_ID).one().user.username is None
        assert Student.query.filter_by(roll_number=NEW_ROLL).one().user.username is None


# ----------------------------------------------------------------- subjects
def test_seed_default_subjects_is_idempotent(web_app):
    with web_app.app_context():
        assert S.seed_default_subjects() == 5
        assert S.seed_default_subjects() == 0
        assert {s.name for s in Subject.query.all()} == {
            "Java", "Python", "Machine Learning", "Artificial Intelligence", "Web Technology"}


def test_seed_cli_command(web_app):
    result = web_app.test_cli_runner().invoke(args=["seed-subjects"])
    assert result.exit_code == 0 and "5 created" in result.output
    again = web_app.test_cli_runner().invoke(args=["seed-subjects"])
    assert "0 created" in again.output


def test_subject_add_edit_toggle_and_duplicates(web_app, admin):
    assert admin.post("/admin/subjects/add", data={"code": "sdt1", "name": "Sd Subject One"}).status_code == 302
    with web_app.app_context():
        sid = Subject.query.filter_by(code="SDT1").one().id  # code upper-cased
    for data in ({"code": "SDT1", "name": "Other"}, {"code": "SDT2", "name": "sd subject one"}):
        response = admin.post("/admin/subjects/add", data=data)
        assert response.status_code == 200 and "already exists" in response.get_data(as_text=True)
    assert admin.post(f"/admin/subjects/{sid}/edit", data={"code": "SDT1", "name": "Sd Renamed"}).status_code == 302
    assert admin.post(f"/admin/subjects/{sid}/toggle").status_code == 302
    with web_app.app_context():
        subject = db.session.get(Subject, sid)
        assert subject.name == "Sd Renamed" and subject.is_active is False


def test_invalid_subject_input_rejected_and_never_rendered_raw(web_app, admin):
    response = admin.post("/admin/subjects/add", data={"code": "a b", "name": "Sd <b>x</b>"})
    html = response.get_data(as_text=True)
    assert response.status_code == 200 and "<b>x</b>" not in html and "Code must be" in html
    with web_app.app_context():
        assert Subject.query.count() == 0


# -------------------------------------------------------------- assignments
def test_assign_and_unassign_subjects(web_app, admin):
    tid = teacher_pk(web_app)
    s1, s2 = make_subject(web_app, "SDT5", "Sd Five"), make_subject(web_app, "SDT6", "Sd Six")
    assert admin.post(f"/admin/teachers/{tid}/subjects", data={"subject_ids": [str(s1), str(s2)]}).status_code == 302
    assert assigned(web_app, tid) == {s1, s2}
    assert "Sd Five" in admin.get("/admin/assignments").get_data(as_text=True)
    admin.post(f"/admin/teachers/{tid}/subjects", data={"subject_ids": [str(s1)]})
    assert assigned(web_app, tid) == {s1}
    admin.post(f"/admin/teachers/{tid}/subjects", data={})
    assert assigned(web_app, tid) == set()


def test_assigning_twice_does_not_duplicate(web_app, admin):
    tid, s1 = teacher_pk(web_app), make_subject(web_app, "SDT5", "Sd Five")
    admin.post(f"/admin/teachers/{tid}/subjects", data={"subject_ids": [str(s1)]})
    admin.post(f"/admin/teachers/{tid}/subjects", data={"subject_ids": [str(s1)]})
    with web_app.app_context():
        assert TeacherSubject.query.filter_by(teacher_id=tid, subject_id=s1).count() == 1


def test_cannot_assign_inactive_unknown_or_garbage_subject(web_app, admin):
    tid = teacher_pk(web_app)
    inactive = make_subject(web_app, "SDT7", "Sd Seven", active=False)
    for bad in ([inactive], [999999], ["abc"]):
        response = admin.post(f"/admin/teachers/{tid}/subjects", data={"subject_ids": [str(x) for x in bad]})
        assert response.status_code == 200, bad
        assert "invalid" in response.get_data(as_text=True)
    assert assigned(web_app, tid) == set()


def test_assignments_page_lists_teacher_by_name(web_app, admin):
    page = admin.get("/admin/assignments").get_data(as_text=True)
    assert "Teacher One" in page


# -------------------------------------------------- existing tables untouched

def test_multicollege_models_preserve_user_columns_and_add_college_id():
    assert {Subject.__tablename__, TeacherSubject.__tablename__} == {
        "subjects", "teacher_subjects"
    }

    assert set(User.__table__.columns.keys()) == {
        "id", "role", "username", "email", "full_name", "password_hash",
        "is_active", "created_at", "updated_at", "last_login_at"
    }

    assert set(Teacher.__table__.columns.keys()) == {
        "id", "college_id", "user_id", "teacher_id",
        "department", "created_at", "updated_at"
    }

    assert {
        "id", "college_id", "user_id", "roll_number",
        "created_at", "updated_at"
    }.issubset(set(Student.__table__.columns.keys()))

    assert {
        "department_id", "program_id", "admission_year",
        "current_semester"
    }.issubset(set(Student.__table__.columns.keys()))
