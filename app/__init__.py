"""Application factory for the Student Performance Prediction project."""
import os

from flask import Flask, render_template, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError

from config import config_by_name
from app.extensions import csrf, db, login_manager, migrate


def create_app(config_name=None):
    # APP_ENV selects the configuration: development, testing or production.
    # "or" also covers an empty APP_ENV= line in .env.
    config_name = config_name or os.environ.get("APP_ENV") or "development"
    if config_name not in config_by_name:
        raise RuntimeError(
            f"Unknown APP_ENV '{config_name}'. "
            f"Use one of: {', '.join(config_by_name)}."
        )

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name])

    if config_name == "production":
        config_by_name[config_name].init_check()

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to your .env file, for example: "
            "mysql+pymysql://USER:PASSWORD@localhost:3306/DATABASE_NAME"
        )

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    from app import models  # noqa: F401  (registers models for migrations)

    from app.auth import bp as auth_bp
    from app.admin import bp as admin_bp
    from app.teacher import bp as teacher_bp
    from app.student import bp as student_bp
    from app.platform_super_admin import bp as platform_super_admin_bp
    from app.college_admin import bp as college_admin_bp
    from app.college_registration import bp as college_registration_bp

    for blueprint in (
    auth_bp,
    admin_bp,
    teacher_bp,
    student_bp,
    platform_super_admin_bp,
    college_admin_bp,
    college_registration_bp,
):
     app.register_blueprint(blueprint)
        
    from app.admin_mgmt import init_admin_mgmt
    init_admin_mgmt(app)

    @app.route("/")
    def index():
        return render_template("index.html")

    for code in (403, 404, 500):
        app.register_error_handler(
            code, lambda e, c=code: (render_template(f"errors/{c}.html"), c)
        )

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return render_template("errors/400.html"), 400

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        # Stop the browser caching private pages (Back button after logout).
        if request.endpoint != "static" and current_user.is_authenticated:
            response.headers["Cache-Control"] = "no-store"
        return response

    return app
