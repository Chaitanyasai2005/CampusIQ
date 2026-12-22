import pytest

from app.auth.decorators import role_required
from app.auth.utils import is_safe_redirect_url
from tests.conftest import OTHER_STUDENT_ROLL, STUDENT_ROLL, login_as

HOME = {"admin": "/admin/", "teacher": "/teacher/", "student": "/student/",  "platform_super_admin": "/platform-super-admin/",}


# ---------- anonymous visitors ----------
@pytest.mark.parametrize("path", list(HOME.values()))
def test_anonymous_user_is_redirected_to_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_redirect_remembers_requested_page(client):
    response = client.get("/admin/")
    assert "next=" in response.headers["Location"]


# ---------- every role against every dashboard ----------
@pytest.mark.parametrize("role", list(HOME))
@pytest.mark.parametrize("path", list(HOME.values()))
def test_role_access_matrix(client, role, path):
    login_as(client, role)
    expected = 200 if path == HOME[role] else 403
    assert client.get(path).status_code == expected


def test_admin_can_open_admin_dashboard(client):
    login_as(client, "admin")
    response = client.get("/admin/")
    assert response.status_code == 200
    assert b"Admin Dashboard" in response.data


def test_teacher_can_open_teacher_dashboard(client):
    login_as(client, "teacher")
    response = client.get("/teacher/")
    assert response.status_code == 200
    assert b"Teacher Dashboard" in response.data
    assert b"T001" in response.data


def test_student_can_open_student_dashboard(client):
    login_as(client, "student")
    response = client.get("/student/")
    assert response.status_code == 200
    assert b"Student Dashboard" in response.data


def test_students_and_teachers_cannot_open_admin_pages(client):
    login_as(client, "student")
    assert client.get("/admin/").status_code == 403
    client.post("/auth/logout")
    login_as(client, "teacher")
    assert client.get("/admin/").status_code == 403


def test_forbidden_page_is_styled(client):
    login_as(client, "student")
    response = client.get("/admin/")
    assert response.status_code == 403
    assert b"Access denied" in response.data


# ---------- students see only their own data ----------
def test_student_dashboard_shows_only_own_roll_number(client):
    login_as(client, "student")
    html = client.get("/student/").get_data(as_text=True)
    assert STUDENT_ROLL in html
    assert OTHER_STUDENT_ROLL not in html


# ---------- headers ----------
def test_private_pages_are_not_cached(client):
    login_as(client, "admin")
    assert client.get("/admin/").headers["Cache-Control"] == "no-store"


def test_security_headers_present(client):
    headers = client.get("/").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"


# ---------- helpers ----------
def test_role_required_rejects_invalid_roles():
    with pytest.raises(ValueError):
        role_required("hacker")
    with pytest.raises(ValueError):
        role_required()


@pytest.mark.parametrize(
    "target, safe",
    [
        ("/admin/", True),
        ("/student/?x=1", True),
        ("http://evil.example/", False),
        ("https://evil.example", False),
        ("//evil.example", False),
        ("/\\evil.example", False),
        ("javascript:alert(1)", False),
        ("admin/", False),
        ("", False),
        (None, False),
    ],
)
def test_is_safe_redirect_url(target, safe):
    assert is_safe_redirect_url(target) is safe

# ---------- Platform Super Admin permissions ----------

def test_platform_super_admin_can_open_own_dashboard(client):
    login_as(client, "platform_super_admin")
    response = client.get("/platform-super-admin/")
    assert response.status_code == 200
    assert b"Platform Super Admin Dashboard" in response.data


def test_platform_super_admin_cannot_open_admin_dashboard(client):
    login_as(client, "platform_super_admin")
    assert client.get("/admin/").status_code == 403


def test_normal_admin_cannot_open_platform_super_admin_dashboard(client):
    login_as(client, "admin")
    assert client.get("/platform-super-admin/").status_code == 403


def test_platform_super_admin_login_page_is_available(client):
    response = client.get("/auth/login/platform-super-admin")
    assert response.status_code == 200