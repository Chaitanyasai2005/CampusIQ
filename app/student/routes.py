from flask import render_template
from flask_login import current_user

from app.auth.decorators import student_required
from app.student import bp


@bp.route("/")
@student_required
def dashboard():
    # Only the logged-in student's own profile is ever loaded.
    return render_template(
        "student/dashboard.html", profile=current_user.student_profile
    )
