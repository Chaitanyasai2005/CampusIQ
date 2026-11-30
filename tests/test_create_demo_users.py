import importlib.util
import pathlib

from app.models import Student, Teacher, User

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "create_demo_users.py"
GOOD = "Sample-Pass-123"  # synthetic test password


def load_script():
    spec = importlib.util.spec_from_file_location("create_demo_users_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_passwords(monkeypatch, passwords):
    passwords = iter(passwords)
    monkeypatch.setattr("getpass.getpass", lambda prompt="": next(passwords))


def test_script_creates_labelled_synthetic_accounts(app, monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    fake_passwords(monkeypatch, [GOOD, GOOD])
    assert load_script().main(app) == 0
    teacher = Teacher.query.filter_by(teacher_id="DEMOT001").one()
    student = Student.query.filter_by(roll_number="DEMO25S001").one()
    assert "synthetic" in teacher.user.full_name.lower()
    assert "synthetic" in student.user.full_name.lower()
    assert teacher.user.check_password(GOOD)
    assert teacher.user.password_hash != GOOD


def test_script_skips_existing_demo_accounts(app, monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    script = load_script()
    fake_passwords(monkeypatch, [GOOD, GOOD])
    assert script.main(app) == 0
    fake_passwords(monkeypatch, [GOOD, GOOD])
    assert script.main(app) == 0
    assert User.query.count() == 2


def test_script_rejects_mismatched_passwords(app, monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    fake_passwords(monkeypatch, [GOOD, "Other-Pass-999"])
    assert load_script().main(app) == 1
    assert User.query.count() == 0


def test_script_refuses_to_run_in_production(app, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    assert load_script().main(app) == 1
    assert User.query.count() == 0
