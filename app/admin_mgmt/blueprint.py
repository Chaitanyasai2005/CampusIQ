"""Blueprint, common Admin role guard, CSRF check and the management home page."""
from functools import wraps

from flask import Blueprint, abort, current_app, render_template, url_for
from flask_login import current_user

from .compat import Student, Teacher, db, has_role
from .security import csrf_fields

bp = Blueprint("admin_mgmt", __name__, url_prefix="/admin", template_folder="templates")


def _guard():
    """Runs before EVERY route of this blueprint: login + Admin role.

    (CSRF on POST is enforced app-wide by your global CSRFProtect.)
    """
    if not current_user.is_authenticated:
        return current_app.login_manager.unauthorized()
    if not has_role(current_user, "admin"):
        abort(403)


bp.before_request(_guard)


def admin_required(view):
    """Optional decorator to protect OTHER admin routes (e.g. your existing dashboard)."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return current_app.login_manager.unauthorized()
        if not has_role(current_user, "admin"):
            abort(403)
        return view(*args, **kwargs)
    return wrapper


@bp.after_request
def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.context_processor
def _inject():
    return {"csrf_fields": csrf_fields,
            "dashboard_url": current_app.config.get("ADMIN_DASHBOARD_URL") or url_for("admin.dashboard")}


@bp.route("/manage")
def home():
    from .models import Subject
    counts = {
        "teachers": db.session.query(Teacher).count(),
        "students": db.session.query(Student).count(),
        "subjects": db.session.query(Subject).filter_by(is_active=True).count(),
    }
    return render_template("admin_mgmt/home.html", counts=counts)
