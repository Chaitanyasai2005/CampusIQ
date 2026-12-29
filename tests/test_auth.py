import re

import pytest

from app.extensions import db
from app.models import User
from tests.conftest import (
    ADMIN_EMAIL,
    ADMIN_USERNAME,
    PASSWORD,
    STUDENT_ROLL,
    TEACHER_ID,
    login,
    login_as,
)


def set_active(app, role, flag):
    with app.app_context():
        for user in User.query.filter_by(role=role).all():
            user.is_active = flag
        db.session.commit()


# ---------- pages ----------
def test_login_select_page_shows_three_options(client):
    html = client.get("/auth/login").get_data(as_text=True)
    assert "/auth/login/admin" in html
    assert "/auth/login/teacher" in html
    assert "/auth/login/student" in html


@pytest.mark.parametrize("role", ["admin", "teacher", "student"])
def test_each_login_page_loads(client, role):
    response = client.get(f"/auth/login/{role}")
    assert response.status_code == 200
    assert b"password" in response.data.lower()


def test_homepage_still_works(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"CampusIQ" in response.data


# ---------- successful logins ----------
def test_admin_login_with_username(client):
    response = login(client, "admin", ADMIN_USERNAME)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/")


def test_admin_login_with_email_case_insensitive(client):
    response = login(client, "admin", ADMIN_EMAIL.upper())
    assert response.status_code == 302


def test_teacher_login_with_teacher_id_case_insensitive(client):
    response = login(client, "teacher", TEACHER_ID.lower())
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/teacher/")


def test_student_login_with_roll_number_case_insensitive(client):
    response = login(client, "student", STUDENT_ROLL.lower())
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/student/")


def test_welcome_message_shown_after_login(client):
    response = login(client, "student", STUDENT_ROLL, follow_redirects=True)
    assert b"Welcome, Student One" in response.data


def test_last_login_is_recorded(web_app, client):
    with web_app.app_context():
        assert User.query.filter_by(username=ADMIN_USERNAME).one().last_login_at is None
    login_as(client, "admin")
    with web_app.app_context():
        assert User.query.filter_by(username=ADMIN_USERNAME).one().last_login_at is not None


def test_login_clears_old_session_data(client):
    with client.session_transaction() as session:
        session["planted"] = "value"
    login_as(client, "admin")
    with client.session_transaction() as session:
        assert "planted" not in session
        assert "_user_id" in session


# ---------- failed logins ----------
@pytest.mark.parametrize(
    "role, identifier",
    [("admin", ADMIN_USERNAME), ("teacher", TEACHER_ID), ("student", STUDENT_ROLL)],
)
def test_wrong_password_rejected(client, role, identifier):
    response = login(client, role, identifier, "Wrong-Pass-999")
    assert response.status_code == 200
    assert b"or password" in response.data
    assert client.get(f"/{role}/").status_code == 302  # still not logged in


@pytest.mark.parametrize(
    "role, identifier",
    [("admin", "nobody"), ("teacher", "T999"), ("student", "25FFMCA999")],
)
def test_unknown_user_rejected(client, role, identifier):
    response = login(client, role, identifier)
    assert response.status_code == 200
    assert b"or password" in response.data


def test_unknown_user_and_wrong_password_give_same_message(client):
    wrong_password = login(client, "student", STUDENT_ROLL, "Wrong-Pass-999")
    unknown_user = login(client, "student", "25FFMCA999")
    pattern = rb"Invalid roll number or password[^<]*"
    assert re.search(pattern, wrong_password.data).group(0) == (
        re.search(pattern, unknown_user.data).group(0)
    )


def test_malformed_ids_rejected_without_error(client):
    assert login(client, "student", "a b!").status_code == 200
    assert login(client, "teacher", "??").status_code == 200


def test_credentials_for_wrong_role_rejected(client):
    # A student's roll number does not work on the teacher form, and so on.
    assert b"or password" in login(client, "teacher", STUDENT_ROLL).data
    assert b"or password" in login(client, "student", TEACHER_ID).data
    assert b"or password" in login(client, "student", ADMIN_USERNAME).data
    assert b"or password" in login(client, "admin", TEACHER_ID).data


def test_blank_fields_show_validation_errors(client):
    response = client.post("/auth/login/student", data={"identifier": "", "password": ""})
    assert response.status_code == 200
    assert b"This field is required" in response.data


def test_inactive_account_cannot_log_in(web_app, client):
    set_active(web_app, "student", False)
    response = login(client, "student", STUDENT_ROLL)
    assert response.status_code == 200
    assert b"deactivated" in response.data


def test_deactivating_user_ends_open_session(web_app, client):
    login_as(client, "student")
    assert client.get("/student/").status_code == 200
    set_active(web_app, "student", False)
    assert client.get("/student/").status_code == 302


def test_password_never_appears_in_responses(client):
    response = login(client, "admin", ADMIN_USERNAME, "Wrong-Pass-999")
    assert b"Wrong-Pass-999" not in response.data


# ---------- logout ----------
def test_logout_ends_session(client):
    login_as(client, "admin")
    assert client.get("/admin/").status_code == 200
    response = client.post("/auth/logout")
    assert response.status_code == 302
    assert client.get("/admin/").status_code == 302
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_logout_shows_message(client):
    login_as(client, "teacher")
    response = client.post("/auth/logout", follow_redirects=True)
    assert b"You have been logged out" in response.data


def test_logout_requires_post(client):
    login_as(client, "admin")
    assert client.get("/auth/logout").status_code == 405
    assert client.get("/admin/").status_code == 200  # still logged in


def test_logged_in_user_is_redirected_away_from_login_pages(client):
    login_as(client, "student")
    for path in ("/auth/login", "/auth/login/admin", "/auth/login/student"):
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/student/")


# ---------- redirects ----------
def test_unsafe_next_url_is_ignored(client):
    response = client.post(
        "/auth/login/admin?next=http://evil.example/",
        data={"identifier": ADMIN_USERNAME, "password": PASSWORD},
    )
    assert response.status_code == 302
    assert "evil.example" not in response.headers["Location"]
    assert response.headers["Location"].endswith("/admin/")


def test_safe_next_url_is_followed(client):
    response = client.post(
        "/auth/login/admin?next=/admin/",
        data={"identifier": ADMIN_USERNAME, "password": PASSWORD},
    )
    assert response.headers["Location"].endswith("/admin/")


# ---------- CSRF ----------
def test_post_without_csrf_token_is_rejected(web_app):
    web_app.config["WTF_CSRF_ENABLED"] = True
    client = web_app.test_client()
    response = client.post(
        "/auth/login/admin",
        data={"identifier": ADMIN_USERNAME, "password": PASSWORD},
    )
    assert response.status_code == 400


def test_login_works_with_valid_csrf_token(web_app):
    web_app.config["WTF_CSRF_ENABLED"] = True
    client = web_app.test_client()
    page = client.get("/auth/login/admin").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
    response = client.post(
        "/auth/login/admin",
        data={
            "identifier": ADMIN_USERNAME,
            "password": PASSWORD,
            "csrf_token": token,
        },
    )
    assert response.status_code == 302
