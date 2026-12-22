"""Platform-level administration routes."""

from flask import render_template

from app.platform_super_admin import bp
from app.auth.decorators import platform_super_admin_required


@bp.route("/")
@platform_super_admin_required
def dashboard():
    return render_template("platform_super_admin/dashboard.html")