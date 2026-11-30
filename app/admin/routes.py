from flask import render_template

from app.admin import bp
from app.auth.decorators import admin_required
from app.models import Role, User


@bp.route("/")
@admin_required
def dashboard():
    counts = {
        role: User.query.filter_by(role=role).count() for role in Role.ALL
    }
    return render_template("admin/dashboard.html", counts=counts)
