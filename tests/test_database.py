import pytest
from sqlalchemy import text

from app import create_app
from app.extensions import db
from config import config_by_name


def test_testing_config_uses_in_memory_sqlite():
    app = create_app("testing")
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"


def test_database_session_works():
    app = create_app("testing")
    with app.app_context():
        assert db.session.execute(text("SELECT 1")).scalar() == 1


def test_migrate_extension_is_registered():
    app = create_app("testing")
    assert "migrate" in app.extensions


def test_unknown_app_env_is_rejected():
    with pytest.raises(RuntimeError):
        create_app("banana")


def test_app_env_variable_selects_config(monkeypatch):
    monkeypatch.setenv("APP_ENV", "testing")
    assert create_app().config["TESTING"] is True


def test_empty_app_env_falls_back_to_development(monkeypatch):
    monkeypatch.setenv("APP_ENV", "")
    monkeypatch.setattr(
        config_by_name["development"], "SQLALCHEMY_DATABASE_URI", "sqlite://"
    )
    assert create_app().config["TESTING"] is False


def test_missing_database_url_gives_clear_error(monkeypatch):
    monkeypatch.setattr(
        config_by_name["development"], "SQLALCHEMY_DATABASE_URI", None
    )
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app("development")
