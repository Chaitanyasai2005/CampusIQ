import pytest

from app import create_app
from app.extensions import db
from app.services.user_service import( create_admin, create_student, create_teacher, create_platform_super_admin,)

from app.models.academic_structure import Department, Program
from app.models.college import College

PASSWORD = "Sample-Pass-123"  # synthetic test password

# Synthetic test accounts created by the web_app fixture
ADMIN_USERNAME = "admin.one"
ADMIN_EMAIL = "admin@example.test"
TEACHER_ID = "T001"
STUDENT_ROLL = "25FFMCA006"
OTHER_STUDENT_ROLL = "25FFMCA007"


@pytest.fixture
def app():
    """A fresh app with an empty in-memory SQLite database (never MySQL).

    An app context stays open during the test, which is what the model
    tests need to use db.session directly.
    """
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()



@pytest.fixture
def web_app():
    """Browser tests with synthetic users and academic structure."""
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False

    with app.app_context():
        db.create_all()

        create_admin(ADMIN_USERNAME, PASSWORD, "Admin One", ADMIN_EMAIL)

        create_platform_super_admin(
            "platform.root",
            PASSWORD,
            "Platform Root",
            "platform@example.test",
        )

        # Create a synthetic approved college.
        college = College(
    name="Test College",
    slug="test-college",
    status="approved",
)
        db.session.add(college)
        db.session.flush()

        department = Department(
            college_id=college.id,
            code="MCA",
            name="Computer Applications",
        )
        db.session.add(department)
        db.session.flush()

        program = Program(
            college_id=college.id,
            department_id=department.id,
            code="MCA",
            name="Master of Computer Applications",
            qualification="PG",
            total_semesters=4,
        )
        db.session.add(program)
        db.session.commit()

        create_teacher(
            TEACHER_ID,
            PASSWORD,
            "Teacher One",
            department="MCA",
            college_id=college.id,
        )

        create_student(
            STUDENT_ROLL,
            PASSWORD,
            "Student One",
            college_id=college.id,
            department_id=department.id,
            program_id=program.id,
            current_semester=1,
        )

        create_student(
            OTHER_STUDENT_ROLL,
            PASSWORD,
            "Student Two",
            college_id=college.id,
            department_id=department.id,
            program_id=program.id,
            current_semester=1,
        )

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()



@pytest.fixture
def client(web_app):
    return web_app.test_client()


def login(client, role, identifier, password=PASSWORD, **kwargs):
    """POST to the appropriate role-specific login route."""
    login_route = {
        "platform_super_admin": "platform-super-admin",
    }.get(role, role)

    return client.post(
        f"/auth/login/{login_route}",
        data={"identifier": identifier, "password": password},
        **kwargs,
    )

def login_as(client, role):
    """Log in as a synthetic user for the requested role."""
    identifier = {
        "admin": ADMIN_USERNAME,
        "teacher": TEACHER_ID,
        "student": STUDENT_ROLL,
        "platform_super_admin": "platform.root",
    }[role]

    response = login(client, role, identifier)
    assert response.status_code == 302
    return response