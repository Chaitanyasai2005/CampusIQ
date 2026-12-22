
import importlib.util
import pathlib

from app.models import User
from app.models.user import Role

SCRIPT = (
    pathlib.Path(__file__).resolve().parents[1]
    / "scripts"
    / "create_platform_super_admin.py"
)
GOOD = "Sample-Pass-123"  # synthetic test password


def load_script():
    spec = importlib.util.spec_from_file_location(
        "create_platform_super_admin_script", SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_prompts(monkeypatch, inputs, passwords):
    inputs, passwords = iter(inputs), iter(passwords)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
    monkeypatch.setattr("getpass.getpass", lambda prompt="": next(passwords))


def test_script_creates_platform_super_admin_with_hashed_password(
    app, monkeypatch, capsys
):
    fake_prompts(
        monkeypatch,
        ["platform.root", "Platform Root", "root@example.test"],
        [GOOD, GOOD],
    )

    assert load_script().main(app) == 0

    user = User.query.filter_by(username="platform.root").one()
    assert user.role == Role.PLATFORM_SUPER_ADMIN
    assert user.password_hash != GOOD
    assert user.check_password(GOOD)

    out = capsys.readouterr().out
    assert GOOD not in out


def test_script_rejects_mismatched_passwords(app, monkeypatch):
    fake_prompts(
        monkeypatch,
        ["platform.root", "Platform Root", ""],
        [GOOD, "Other-Pass-999"],
    )

    assert load_script().main(app) == 1
    assert User.query.count() == 0


def test_script_rejects_weak_password(app, monkeypatch):
    fake_prompts(
        monkeypatch,
        ["platform.root", "Platform Root", ""],
        ["weak", "weak"],
    )

    assert load_script().main(app) == 1
    assert User.query.count() == 0


def test_script_asks_before_creating_second_platform_super_admin(
    app, monkeypatch
):
    fake_prompts(
        monkeypatch,
        ["platform.root", "Platform Root", ""],
        [GOOD, GOOD],
    )

    script = load_script()
    assert script.main(app) == 0

    fake_prompts(monkeypatch, ["n"], [])

    assert script.main(app) == 0
    assert User.query.filter_by(
        role=Role.PLATFORM_SUPER_ADMIN
    ).count() == 1
