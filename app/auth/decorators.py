"""Role-based access decorators.

Usage:
    @bp.route("/")
    @admin_required
    def dashboard(): ...

Anonymous visitors are sent to the login page. A logged-in user with the
wrong role gets a 403 "Access denied" page.
"""
from functools import wraps

from flask import abort, current_app
from flask_login import current_user

from app.models.user import Role


def role_required(*roles):
    if not roles or any(role not in Role.ALL for role in roles):
        raise ValueError("role_required needs one or more valid roles.")

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return current_app.login_manager.unauthorized()
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


admin_required = role_required(Role.ADMIN)
teacher_required = role_required(Role.TEACHER)
student_required = role_required(Role.STUDENT)
