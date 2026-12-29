"""Login and logout routes for Admin, Teacher and Student."""
from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth import bp
from app.auth.forms import AdminLoginForm, StudentLoginForm, TeacherLoginForm
from app.auth.utils import dashboard_url_for, is_safe_redirect_url
from app.extensions import db, login_manager
from app.models import Role, Student, Teacher, User
from app.models.student import normalize_roll_number
from app.models.teacher import normalize_teacher_id
from app.models.user import utcnow

DEACTIVATED_MESSAGE = (
    "This account has been deactivated. Please contact the administrator."
)

_dummy_hash = None


def _waste_time_like_a_real_check(password):
    """Hash-check a dummy value so unknown IDs take as long as known ones."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = generate_password_hash("not-a-real-password-123")
    check_password_hash(_dummy_hash, password)


@login_manager.user_loader
def load_user(user_id):
    try:
        user = db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
    # A deactivated user loses access immediately, even with an open session.
    if user is None or not user.is_active:
        return None
    return user


# ---- finders: return a User or None (never raise on bad input) --------
def _find_admin(identifier):
    ident = identifier.strip().lower()
    if not ident:
        return None
    return User.query.filter(
        User.role == Role.ADMIN,
        or_(User.username == ident, User.email == ident),
    ).first()
def _find_college_admin(identifier):
    ident = identifier.strip().lower()
    if not ident:
        return None
    return User.query.filter(
        User.role == Role.COLLEGE_ADMIN,
        or_(User.username == ident, User.email == ident),
    ).first()
def _find_platform_super_admin(identifier):
    ident = identifier.strip().lower()
    if not ident:
        return None
    return User.query.filter(
        User.role == Role.PLATFORM_SUPER_ADMIN,
        or_(User.username == ident, User.email == ident),
    ).first()

def _find_teacher(identifier):
    try:
        teacher_id = normalize_teacher_id(identifier)
    except ValueError:
        return None
    teacher = Teacher.query.filter_by(teacher_id=teacher_id).first()
    return teacher.user if teacher else None


def _find_student(identifier):
    try:
        roll_number = normalize_roll_number(identifier)
    except ValueError:
        return None
    student = Student.query.filter_by(roll_number=roll_number).first()
    return student.user if student else None


def _complete_login(user):
    user.last_login_at = utcnow()
    db.session.commit()
    session.clear()  # drop any pre-login session data (session fixation)
    login_user(user, remember=False)
    session.permanent = True  # expires after PERMANENT_SESSION_LIFETIME
    flash(f"Welcome, {user.full_name}.", "success")
    target = request.args.get("next")
    if target and is_safe_redirect_url(target):
        return redirect(target)
    return redirect(dashboard_url_for(user))


def _login_view(role, form_class, finder, template, invalid_message):
    if current_user.is_authenticated:
        return redirect(dashboard_url_for(current_user))

    form = form_class()
    if form.validate_on_submit():
        password = form.password.data
        user = finder(form.identifier.data)
        if user is None or user.role != role:
            _waste_time_like_a_real_check(password)
            flash(invalid_message, "danger")
        elif not user.check_password(password):
            # Same message as an unknown ID, so attackers learn nothing.
            flash(invalid_message, "danger")
        elif not user.is_active:
            flash(DEACTIVATED_MESSAGE, "warning")
        else:
            return _complete_login(user)
    return render_template(template, form=form)


# ---- routes -----------------------------------------------------------
@bp.route("/login")
def login_select():
    if current_user.is_authenticated:
        return redirect(dashboard_url_for(current_user))
    return render_template("auth/login_select.html")


@bp.route("/login/admin", methods=["GET", "POST"])
def login_admin():
    return _login_view(
        Role.ADMIN, AdminLoginForm, _find_admin, "auth/login_admin.html",
        "Invalid username or password. Please try again.",
    )
@bp.route("/login/college-admin", methods=["GET", "POST"])
def login_college_admin():
    return _login_view(
        Role.COLLEGE_ADMIN,
        AdminLoginForm,
        _find_college_admin,
        "auth/login_college_admin.html",
        "Invalid username or password. Please try again.",
    )
@bp.route("/login/platform-super-admin", methods=["GET", "POST"])
def login_platform_super_admin():
    return _login_view(
        Role.PLATFORM_SUPER_ADMIN,
        AdminLoginForm,
        _find_platform_super_admin,
        "auth/login_platform_super_admin.html",
        "Invalid username or password. Please try again.",
    )

@bp.route("/login/teacher", methods=["GET", "POST"])
def login_teacher():
    return _login_view(
        Role.TEACHER, TeacherLoginForm, _find_teacher, "auth/login_teacher.html",
        "Invalid teacher ID or password. Please try again.",
    )


@bp.route("/login/student", methods=["GET", "POST"])
def login_student():
    return _login_view(
        Role.STUDENT, StudentLoginForm, _find_student, "auth/login_student.html",
        "Invalid roll number or password. Please try again.",
    )


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login_select"))
