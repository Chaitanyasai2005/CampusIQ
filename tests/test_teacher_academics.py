from app.extensions import db
from app.admin_mgmt.models import Subject, TeacherSubject
from app.models import Teacher
from app.models.user import User
from app.services.user_service import create_student
from tests.conftest import login_as



def _assigned_subject(app):
    with app.app_context():
        from app.models.academic_structure import Program

        teacher = db.session.query(Teacher).filter_by(
            teacher_id="T001"
        ).one()

        program = db.session.query(Program).filter_by(
            code="MCA"
        ).one()

        subject = Subject(
            college_id=teacher.college_id,
            program_id=program.id,
            code="PY",
            name="Python",
            is_active=True,
        )

        db.session.add(subject)
        db.session.flush()

        db.session.add(
            TeacherSubject(
                teacher_id=teacher.id,
                subject_id=subject.id,
                semester=1,
            )
        )

        db.session.commit()
        return subject.id



def test_teacher_dashboard_shows_only_assigned_subjects(client, web_app):
    subject_id = _assigned_subject(web_app)
    login_as(client, "teacher")
    response = client.get("/teacher/")
    assert response.status_code == 200
    assert b"Python" in response.data
    assert b"Open subject" in response.data


def test_teacher_cannot_open_unassigned_subject(client, web_app):
    with web_app.app_context():
        subject = Subject(code="JAVA", name="Java", is_active=True)
        db.session.add(subject)
        db.session.commit()
        subject_id = subject.id
    login_as(client, "teacher")
    assert client.get(f"/teacher/subjects/{subject_id}").status_code == 404


def test_teacher_can_save_marks_and_attendance(client, web_app):
    subject_id = _assigned_subject(web_app)
    with web_app.app_context():
        from app.models import Student
        student = db.session.query(Student).filter_by(roll_number="25FFMCA006").one()
        student_id = student.id
    login_as(client, "teacher")
    response = client.post(f"/teacher/subjects/{subject_id}", data={
        "student_id": student_id, "academic_year": "2026-2027", "semester": "1",
        "mid1": "25", "mid2": "28", "assignment1": "26", "assignment2": "29",
        "classes_conducted": "20", "classes_attended": "18",
    })
    assert response.status_code == 302
    with web_app.app_context():
        from app.academic.models import AcademicRecord
        record = db.session.query(AcademicRecord).one()
        assert (record.mid1, record.mid2, record.assignment1, record.assignment2) == (25, 28, 26, 29)
        assert (record.classes_conducted, record.classes_attended) == (20, 18)


def test_teacher_rejects_invalid_marks_and_attendance(client, web_app):
    subject_id = _assigned_subject(web_app)
    with web_app.app_context():
        from app.models import Student
        student_id = db.session.query(Student).filter_by(roll_number="25FFMCA006").one().id
    login_as(client, "teacher")
    response = client.post(f"/teacher/subjects/{subject_id}", data={
        "student_id": student_id, "academic_year": "2026-2027", "semester": "1",
        "mid1": "31", "classes_conducted": "10", "classes_attended": "11",
    })
    assert response.status_code == 302
    with web_app.app_context():
        from app.academic.models import AcademicRecord
        assert db.session.query(AcademicRecord).count() == 0


def test_student_cannot_access_teacher_subject_page(client, web_app):
    subject_id = _assigned_subject(web_app)
    login_as(client, "student")
    assert client.get(f"/teacher/subjects/{subject_id}").status_code == 403
