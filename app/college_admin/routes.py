
"""College Admin dashboard, teacher and subject management."""

from flask import (
    render_template, abort, flash, redirect, request, url_for
)
from flask_login import current_user
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError

from app.college_admin import bp
from app.auth.decorators import role_required
from app.extensions import db
from app.models import (
    Role, College, CollegeMembership, Teacher, Student, User , Department , Program
)
from app.models.teacher import normalize_teacher_id
from app.models.user import normalize_email, validate_password_strength
from app.services.user_service import create_teacher, create_student ,UserCreationError

from app.admin_mgmt.models import Subject, TeacherSubject
from app.admin_mgmt.validators import clean, validate_subject


college_admin_required = role_required(Role.COLLEGE_ADMIN)


# ---------------------------------------------------------
# COLLEGE SECURITY HELPERS
# ---------------------------------------------------------

def _college_context():
    """Return the active college membership and approved college."""
    membership = CollegeMembership.query.filter_by(
        user_id=current_user.id,
        role=Role.COLLEGE_ADMIN,
        status="active",
    ).first()

    if membership is None:
        abort(403)

    college = db.session.get(College, membership.college_id)

    if college is None or college.status != "approved":
        abort(403)

    return membership, college


def _load_teacher(college_id, teacher_id):
    """Load a teacher only if they belong to this college."""
    return Teacher.query.filter_by(
        id=teacher_id,
        college_id=college_id,
    ).first_or_404()


def _load_subject(college_id, subject_id):
    """Load a subject only if it belongs to this college."""
    return Subject.query.filter_by(
        id=subject_id,
        college_id=college_id,
    ).first_or_404()

def _load_department(college_id, department_id):
    """Load a department only if it belongs to this college."""
    return Department.query.filter_by(
        id=department_id,
        college_id=college_id,
    ).first_or_404()

def _load_program(college_id, program_id):
    """Load a program only if it belongs to this college."""
    return Program.query.filter_by(
        id=program_id,
        college_id=college_id,
    ).first_or_404()

def _program_form_values(program=None):
    if request.method == "POST":
        return {
            "department_id": request.form.get("department_id", "").strip(),
            "name": request.form.get("name", "").strip(),
            "code": request.form.get("code", "").strip().upper(),
            "qualification": request.form.get("qualification", "").strip(),
            "total_semesters": request.form.get("total_semesters", "").strip(),
            "duration_years": request.form.get("duration_years", "").strip(),
        }

    if program is None:
        return {
            "department_id": "",
            "name": "",
            "code": "",
            "qualification": "",
            "total_semesters": "4",
            "duration_years": "2",
        }

    return {
        "department_id": str(program.department_id),
        "name": program.name,
        "code": program.code,
        "qualification": program.qualification or "",
        "total_semesters": str(program.total_semesters),
        "duration_years": str(program.duration_years or ""),
    }

def _validate_program(values, college_id, program=None):
    errors = {}

    department_id = None
    total_semesters = None
    duration_years = None

    try:
        department_id = int(values["department_id"])
    except (TypeError, ValueError):
        errors["department_id"] = "Please select a department."

    try:
        total_semesters = int(values["total_semesters"])
        if not 1 <= total_semesters <= 12:
            errors["total_semesters"] = "Semesters must be between 1 and 12."
    except (TypeError, ValueError):
        errors["total_semesters"] = "Enter a valid number of semesters."

    if values["duration_years"]:
        try:
            duration_years = int(values["duration_years"])
            if not 1 <= duration_years <= 6:
                errors["duration_years"] = "Duration must be between 1 and 6 years."
        except (TypeError, ValueError):
            errors["duration_years"] = "Enter a valid duration."

    if not values["name"]:
        errors["name"] = "Program name is required."
    elif len(values["name"]) > 150:
        errors["name"] = "Program name must not exceed 150 characters."

    if not values["code"]:
        errors["code"] = "Program code is required."
    elif len(values["code"]) > 30:
        errors["code"] = "Program code must not exceed 30 characters."

    if len(values["qualification"]) > 80:
        errors["qualification"] = "Qualification must not exceed 80 characters."

    if errors:
        return errors

    department = Department.query.filter_by(
        id=department_id,
        college_id=college_id,
        is_active=True,
    ).first()

    if not department:
        errors["department_id"] = "Select an active department from your college."
        return errors

    duplicate_code = Program.query.filter(
        Program.college_id == college_id,
        func.lower(Program.code) == values["code"].lower(),
    )

    if program is not None:
        duplicate_code = duplicate_code.filter(
            Program.id != program.id
        )

    if duplicate_code.first():
        errors["code"] = "This program code already exists."

    return errors

def _department_form_values(department=None):
    if request.method == "POST":
        return {
            "name": request.form.get("name", "").strip(),
            "code": request.form.get("code", "").strip().upper(),
            "description": request.form.get("description", "").strip(),
        }

    if department is None:
        return {
            "name": "",
            "code": "",
            "description": "",
        }

    return {
        "name": department.name,
        "code": department.code,
        "description": department.description or "",
    }


def _validate_department(values, college_id, department=None):
    errors = {}

    if not values["name"]:
        errors["name"] = "Department name is required."
    elif len(values["name"]) > 120:
        errors["name"] = "Department name must not exceed 120 characters."

    if not values["code"]:
        errors["code"] = "Department code is required."
    elif len(values["code"]) > 30:
        errors["code"] = "Department code must not exceed 30 characters."

    if len(values["description"]) > 255:
        errors["description"] = "Description must not exceed 255 characters."

    if errors:
        return errors

    duplicate_code = Department.query.filter(
        Department.college_id == college_id,
        func.lower(Department.code) == values["code"].lower(),
    )

    duplicate_name = Department.query.filter(
        Department.college_id == college_id,
        func.lower(Department.name) == values["name"].lower(),
    )

    if department is not None:
        duplicate_code = duplicate_code.filter(
            Department.id != department.id
        )
        duplicate_name = duplicate_name.filter(
            Department.id != department.id
        )

    if duplicate_code.first():
        errors["code"] = "This department code already exists."

    if duplicate_name.first():
        errors["name"] = "This department name already exists."

    return errors

# ---------------------------------------------------------
# TEACHER FORM AND VALIDATION
# ---------------------------------------------------------

def _teacher_form_values(profile=None):
    if request.method == "POST":
        return {
            "full_name": request.form.get("full_name", "").strip(),
            "employee_id": request.form.get("employee_id", "").strip(),
            "email": request.form.get("email", "").strip(),
            "department": request.form.get("department", "").strip(),
        }

    if profile is None:
        return {
            "full_name": "",
            "employee_id": "",
            "email": "",
            "department": "",
        }

    return {
        "full_name": profile.user.full_name,
        "employee_id": profile.teacher_id,
        "email": profile.user.email or "",
        "department": profile.department or "",
    }


def _validate_teacher(values, password, profile=None):
    """Validate teacher fields and globally unique account identifiers."""
    errors = {}

    if not values["full_name"]:
        errors["full_name"] = "Full name is required."
    elif len(values["full_name"]) > 120:
        errors["full_name"] = "Name must be at most 120 characters."

    try:
        teacher_id = normalize_teacher_id(values["employee_id"])
    except (TypeError, ValueError) as exc:
        errors["employee_id"] = str(exc)
        teacher_id = None

    try:
        email = normalize_email(values["email"])
    except (TypeError, ValueError) as exc:
        errors["email"] = str(exc)
        email = None

    if not values["department"]:
        errors["department"] = "Department is required."
    elif len(values["department"]) > 120:
        errors["department"] = "Department must be at most 120 characters."

    if teacher_id:
        duplicate_id = Teacher.query.filter(
            Teacher.teacher_id == teacher_id
        )
        if profile is not None:
            duplicate_id = duplicate_id.filter(
                Teacher.id != profile.id
            )
        if duplicate_id.first():
            errors["employee_id"] = "That Teacher ID is already registered."

    if email:
        duplicate_email = User.query.filter(User.email == email)
        if profile is not None:
            duplicate_email = duplicate_email.filter(
                User.id != profile.user_id
            )
        if duplicate_email.first():
            errors["email"] = "That email address is already in use."

    if profile is None or password:
        try:
            validate_password_strength(password)
        except (TypeError, ValueError) as exc:
            errors["password"] = str(exc)

    values["employee_id"] = teacher_id or values["employee_id"]
    values["email"] = email or ""

    return errors

def _student_form_values(profile=None):
    if request.method == "POST":
        return {
            "full_name": request.form.get("full_name", "").strip(),
            "roll_number": request.form.get("roll_number", "").strip().upper(),
            "email": request.form.get("email", "").strip(),
            "department_id": request.form.get("department_id", "").strip(),
            "program_id": request.form.get("program_id", "").strip(),
            "admission_year": request.form.get("admission_year", "").strip(),
            "current_semester": request.form.get("current_semester", "").strip(),
        }

    if profile is None:
        return {
            "full_name": "",
            "roll_number": "",
            "email": "",
            "department_id": "",
            "program_id": "",
            "admission_year": "",
            "current_semester": "1",
        }

    return {
        "full_name": profile.user.full_name,
        "roll_number": profile.roll_number,
        "email": profile.user.email or "",
        "department_id": str(profile.department_id or ""),
        "program_id": str(profile.program_id or ""),
        "admission_year": profile.admission_year or "",
        "current_semester": str(profile.current_semester or ""),
    }


def _validate_student(values, password, college_id, profile=None):
    errors = {}

    if not values["full_name"]:
        errors["full_name"] = "Full name is required."
    elif len(values["full_name"]) > 120:
        errors["full_name"] = "Name must be at most 120 characters."

    try:
        from app.models.student import normalize_roll_number
        roll_number = normalize_roll_number(values["roll_number"])
    except (TypeError, ValueError) as exc:
        errors["roll_number"] = str(exc)
        roll_number = None

    try:
        email = normalize_email(values["email"])
    except (TypeError, ValueError) as exc:
        errors["email"] = str(exc)
        email = None

    if roll_number:
        duplicate = Student.query.filter(
            Student.roll_number == roll_number
        )
        if profile is not None:
            duplicate = duplicate.filter(Student.id != profile.id)
        if duplicate.first():
            errors["roll_number"] = "That roll number is already registered."

    if email:
        duplicate_email = User.query.filter(User.email == email)
        if profile is not None:
            duplicate_email = duplicate_email.filter(
                User.id != profile.user_id
            )
        if duplicate_email.first():
            errors["email"] = "That email address is already in use."

    department = None
    program = None

    try:
        department_id = int(values["department_id"])
        department = Department.query.filter_by(
            id=department_id,
            college_id=college_id,
            is_active=True,
        ).first()
        if department is None:
            errors["department_id"] = "Select an active department."
    except (TypeError, ValueError):
        errors["department_id"] = "Please select a department."

    try:
        program_id = int(values["program_id"])
        program = Program.query.filter_by(
            id=program_id,
            college_id=college_id,
            is_active=True,
        ).first()
        if program is None:
            errors["program_id"] = "Select an active program."
        elif department and program.department_id != department.id:
            errors["program_id"] = "Program must belong to the selected department."
    except (TypeError, ValueError):
        errors["program_id"] = "Please select a program."

    admission_year = values["admission_year"]
    if not admission_year:
        errors["admission_year"] = "Admission year is required."
    elif len(admission_year) > 9:
        errors["admission_year"] = "Admission year is invalid."

    try:
        semester = int(values["current_semester"])
        if semester < 1 or semester > 12:
            raise ValueError()
        if program and semester > program.total_semesters:
            errors["current_semester"] = "Semester exceeds program duration."
    except (TypeError, ValueError):
        errors["current_semester"] = "Enter a valid semester."

    if profile is None or password:
        try:
            validate_password_strength(password)
        except (TypeError, ValueError) as exc:
            errors["password"] = str(exc)

    values["roll_number"] = roll_number or values["roll_number"]
    values["email"] = email or ""

    return errors

# ---------------------------------------------------------
# SUBJECT FORM AND VALIDATION
# ---------------------------------------------------------

def _subject_form_values(subject=None):
    if request.method == "POST":
        return {
            "name": clean(request.form.get("name")),
            "code": clean(request.form.get("code")).upper(),
            "description": clean(request.form.get("description")),
        }

    if subject is None:
        return {
            "name": "",
            "code": "",
            "description": "",
        }

    return {
        "name": subject.name,
        "code": subject.code,
        "description": subject.description or "",
    }


def _validate_college_subject(values, college_id, subject=None):
    """Validate subject fields and uniqueness within the current college."""
    errors = validate_subject(
        values["name"],
        values["code"],
        values["description"],
    )

    if errors:
        return errors

    duplicate_code = Subject.query.filter_by(
        college_id=college_id,
        code=values["code"],
    )

    duplicate_name = Subject.query.filter_by(
        college_id=college_id,
        name=values["name"],
    )

    if subject is not None:
        duplicate_code = duplicate_code.filter(
            Subject.id != subject.id
        )
        duplicate_name = duplicate_name.filter(
            Subject.id != subject.id
        )

    if duplicate_code.first():
        errors["code"] = (
            "This subject code already exists in your college."
        )

    if duplicate_name.first():
        errors["name"] = (
            "This subject name already exists in your college."
        )

    return errors


# ---------------------------------------------------------
# COLLEGE ADMIN DASHBOARD
# ---------------------------------------------------------

@bp.route("/")
@college_admin_required
def dashboard():
    membership, college = _college_context()
    college_id = college.id

    teacher_count = Teacher.query.filter_by(
        college_id=college_id
    ).count()

    student_count = Student.query.filter_by(
        college_id=college_id
    ).count()

    department_count = Department.query.filter_by(
    college_id=college_id
).count()
    return render_template(
        "college_admin/dashboard.html",
        college=college,
        membership=membership,
        teacher_count=teacher_count,
        student_count=student_count,
        department_count=department_count,
    )


# ---------------------------------------------------------
# TEACHER MANAGEMENT
# ---------------------------------------------------------

@bp.route("/teachers")
@college_admin_required
def teachers():
    membership, college = _college_context()

    query = Teacher.query.filter_by(
        college_id=college.id
    )

    search = request.args.get("q", "").strip()

    if search:query = (
            query.join(User, Teacher.user_id == User.id)
            .filter(
                or_(
                    User.full_name.ilike(f"%{search}%"),
                    User.email.ilike(f"%{search}%"),
                    Teacher.teacher_id.ilike(f"%{search}%"),
                    Teacher.department.ilike(f"%{search}%"),
                )
            )
        )

    teacher_list = query.join(
        User, Teacher.user_id == User.id
    ).order_by(User.full_name.asc()).all()

    return render_template(
        "college_admin/teachers.html",
        college=college,
        teachers=teacher_list,
        search=search,
    )


@bp.route("/teachers/add", methods=["GET", "POST"])
@college_admin_required
def add_teacher():
    membership, college = _college_context()

    values = _teacher_form_values()
    errors = {}

    if request.method == "POST":
        password = request.form.get("password", "")
        errors = _validate_teacher(values, password)

        if not errors:
            try:
                create_teacher(
                    teacher_id=values["employee_id"],
                    password=password,
                    full_name=values["full_name"],
                    email=values["email"] or None,
                    department=values["department"],
                    college_id=college.id,
                )

                flash(
                    "Teacher account created successfully.",
                    "success",
                )
                return redirect(url_for("college_admin.teachers"))

            except (UserCreationError, ValueError) as exc:
                errors["form"] = str(exc)

    return render_template(
        "college_admin/teacher_form.html",
        college=college,
        mode="add",
        values=values,
        errors=errors,
    )


@bp.route("/teachers/<int:teacher_id>/edit", methods=["GET", "POST"])
@college_admin_required
def edit_teacher(teacher_id):
    membership, college = _college_context()

    profile = _load_teacher(college.id, teacher_id)
    user = profile.user

    values = _teacher_form_values(profile)
    errors = {}

    if request.method == "POST":
        password = request.form.get("password", "")
        errors = _validate_teacher(values, password, profile)

        if not errors:
            try:
                user.full_name = values["full_name"]
                user.email = values["email"] or None
                profile.teacher_id = values["employee_id"]
                profile.department = values["department"]

                if password:
                    user.set_password(password)

                db.session.commit()

                flash(
                    "Teacher details updated successfully.",
                    "success",
                )
                return redirect(url_for("college_admin.teachers"))

            except (IntegrityError, ValueError):
                db.session.rollback()
                errors["form"] = (
                    "Unable to update teacher. Check the entered details."
                )

    return render_template(
        "college_admin/teacher_form.html",
        college=college,
        mode="edit",
        values=values,
        errors=errors,
    )


@bp.route("/teachers/<int:teacher_id>/toggle", methods=["POST"])
@college_admin_required
def toggle_teacher(teacher_id):
    membership, college = _college_context()

    profile = _load_teacher(college.id, teacher_id)
    user = profile.user

    user.is_active = not user.is_active
    db.session.commit()

    status = "activated" if user.is_active else "deactivated"

    flash(f"Teacher account {status}.", "success")

    return redirect(url_for("college_admin.teachers"))


# ---------------------------------------------------------
# STUDENT MANAGEMENT
# ---------------------------------------------------------

@bp.route("/students")
@college_admin_required
def students():
    membership, college = _college_context()

    query = (
        Student.query
        .join(User, Student.user_id == User.id)
        .filter(Student.college_id == college.id)
    )

    search = request.args.get("q", "").strip()

    if search:
        query = query.filter(
            or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                Student.roll_number.ilike(f"%{search}%"),
            )
        )

    student_list = (
        query
        .order_by(User.full_name.asc())
        .all()
    )

    return render_template(
        "college_admin/students.html",
        college=college,
        students=student_list,
        search=search,
    )
@bp.route("/students/add", methods=["GET", "POST"])
@college_admin_required
def add_student():
    membership, college = _college_context()

    values = _student_form_values()
    errors = {}

    departments = Department.query.filter_by(
        college_id=college.id,
        is_active=True,
    ).order_by(Department.name.asc()).all()

    programs = Program.query.filter_by(
        college_id=college.id,
        is_active=True,
    ).order_by(Program.name.asc()).all()

    if request.method == "POST":
        password = request.form.get("password", "")
        errors = _validate_student(values, password, college.id)

        if not errors:
            try:
                create_student(
                    roll_number=values["roll_number"],
                    password=password,
                    full_name=values["full_name"],
                    email=values["email"] or None,
                    college_id=college.id,
                    department_id=int(values["department_id"]),
                    program_id=int(values["program_id"]),
                    admission_year=values["admission_year"],
                    current_semester=int(values["current_semester"]),
                )

                flash("Student account created successfully.", "success")
                return redirect(url_for("college_admin.students"))

            except (UserCreationError, ValueError) as exc:
                errors["form"] = str(exc)

    return render_template(
        "college_admin/student_form.html",
        college=college,
        mode="add",
        values=values,
        errors=errors,
        departments=departments,
        programs=programs,
    )


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@college_admin_required
def edit_student(student_id):
    membership, college = _college_context()

    profile = Student.query.filter_by(
        id=student_id,
        college_id=college.id,
    ).first_or_404()

    user = profile.user
    values = _student_form_values(profile)
    errors = {}

    departments = Department.query.filter_by(
        college_id=college.id,
        is_active=True,
    ).order_by(Department.name.asc()).all()

    programs = Program.query.filter_by(
        college_id=college.id,
        is_active=True,
    ).order_by(Program.name.asc()).all()

    if request.method == "POST":
        password = request.form.get("password", "")
        errors = _validate_student(
            values, password, college.id, profile
        )

        if not errors:
            try:
                user.full_name = values["full_name"]
                user.email = values["email"] or None

                profile.department_id = int(values["department_id"])
                profile.program_id = int(values["program_id"])
                profile.admission_year = values["admission_year"]
                profile.current_semester = int(values["current_semester"])

                if password:
                    user.set_password(password)

                db.session.commit()

                flash("Student details updated successfully.", "success")
                return redirect(url_for("college_admin.students"))

            except (IntegrityError, ValueError):
                db.session.rollback()
                errors["form"] = (
                    "Unable to update student. Check the entered details."
                )

    return render_template(
        "college_admin/student_form.html",
        college=college,
        mode="edit",
        values=values,
        errors=errors,
        departments=departments,
        programs=programs,
    )


@bp.route("/students/<int:student_id>/toggle", methods=["POST"])
@college_admin_required
def toggle_student(student_id):
    membership, college = _college_context()

    profile = Student.query.filter_by(
        id=student_id,
        college_id=college.id,
    ).first_or_404()

    user = profile.user
    user.is_active = not user.is_active
    db.session.commit()

    status = "activated" if user.is_active else "deactivated"
    flash(f"Student account {status}.", "success")

    return redirect(url_for("college_admin.students"))

# ---------------------------------------------------------
# SUBJECT MANAGEMENT
# ---------------------------------------------------------

@bp.route("/subjects")
@college_admin_required
def subjects():
    membership, college = _college_context()

    subject_list = (
        Subject.query
        .filter_by(college_id=college.id)
        .order_by(Subject.name.asc())
        .all()
    )

    counts = dict(
        db.session.query(
            TeacherSubject.subject_id,
            func.count(TeacherSubject.id),
        )
        .join(
            Subject,
            Subject.id == TeacherSubject.subject_id,
        )
        .filter(Subject.college_id == college.id)
        .group_by(TeacherSubject.subject_id)
        .all()
    )

    return render_template(
        "college_admin/subjects.html",
        college=college,
        subjects=subject_list,
        counts=counts,
    )


@bp.route("/subjects/add", methods=["GET", "POST"])
@college_admin_required
def add_subject():
    membership, college = _college_context()

    values = _subject_form_values()
    errors = {}

    if request.method == "POST":
        errors = _validate_college_subject(
            values,
            college.id,
        )

        if not errors:
            try:
                subject = Subject(
                    college_id=college.id,
                    name=values["name"],
                    code=values["code"],
                    description=values["description"] or None,
                    is_active=True,
                )

                db.session.add(subject)
                db.session.commit()

                flash("Subject created successfully.", "success")
                return redirect(url_for("college_admin.subjects"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = (
                    "Subject code or name already exists in your college."
                )

    return render_template(
        "college_admin/subject_form.html",
        college=college,
        mode="add",
        values=values,
        errors=errors,
    )


@bp.route("/subjects/<int:subject_id>/edit", methods=["GET", "POST"])
@college_admin_required
def edit_subject(subject_id):
    membership, college = _college_context()

    subject = _load_subject(college.id, subject_id)
    values = _subject_form_values(subject)
    errors = {}

    if request.method == "POST":
        errors = _validate_college_subject(
            values,
            college.id,
            subject,
        )

        if not errors:
            try:
                subject.name = values["name"]
                subject.code = values["code"]
                subject.description = values["description"] or None

                db.session.commit()

                flash("Subject updated successfully.", "success")
                return redirect(url_for("college_admin.subjects"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = (
                    "Subject code or name already exists in your college."
                )

    return render_template(
        "college_admin/subject_form.html",
        college=college,
        mode="edit",
        values=values,
        errors=errors,
    )


@bp.route("/subjects/<int:subject_id>/toggle", methods=["POST"])
@college_admin_required
def toggle_subject(subject_id):
    membership, college = _college_context()

    subject = _load_subject(college.id, subject_id)

    subject.is_active = not subject.is_active

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("Could not change subject status.", "danger")
    else:
        status = "activated" if subject.is_active else "deactivated"
        flash(f"Subject {status}.", "success")

    return redirect(url_for("college_admin.subjects"))


# ---------------------------------------------------------
# TEACHER-SUBJECT ASSIGNMENT
# ---------------------------------------------------------

@bp.route(
    "/teachers/<int:teacher_id>/subjects",
    methods=["GET", "POST"],
)
@college_admin_required
def assign_teacher_subjects(teacher_id):
    membership, college = _college_context()
    teacher = _load_teacher(college.id, teacher_id)

    departments = (
        Department.query
        .filter_by(college_id=college.id, is_active=True)
        .order_by(Department.name.asc())
        .all()
    )

    error = None

    # Read selected scope.
    source = request.form if request.method == "POST" else request.args

    try:
        department_id = int(source.get("department_id", "") or 0)
    except (TypeError, ValueError):
        department_id = 0

    try:
        program_id = int(source.get("program_id", "") or 0)
    except (TypeError, ValueError):
        program_id = 0

    try:
        semester = int(source.get("semester", "") or 1)
    except (TypeError, ValueError):
        semester = 1

    selected_department = (
        Department.query.filter_by(
            id=department_id,
            college_id=college.id,
            is_active=True,
        ).first()
        if department_id else None
    )

    programs = []
    selected_program = None
    subjects = []
    assigned_ids = set()

    if selected_department:
        programs = (
            Program.query
            .filter_by(
                college_id=college.id,
                department_id=selected_department.id,
                is_active=True,
            )
            .order_by(Program.name.asc())
            .all()
        )

        selected_program = next(
            (p for p in programs if p.id == program_id),
            None,
        )

    if request.method == "POST":
        if not selected_department:
            error = "Please select a valid department."
        elif not selected_program:
            error = "Please select a valid program."
        elif semester < 1 or semester > selected_program.total_semesters:
            error = "Please select a valid semester for this program."

        if error is None:
            subjects = (
                Subject.query
                .filter_by(
                    college_id=college.id,
                    program_id=selected_program.id,
                    is_active=True,
                )
                .order_by(Subject.name.asc())
                .all()
            )

            raw_ids = request.form.getlist("subject_ids")

            try:
                requested_ids = {int(value) for value in raw_ids}
            except (TypeError, ValueError):
                requested_ids = set()
                error = "Invalid subject selection."

            valid_ids = {subject.id for subject in subjects}

            if error is None and not requested_ids.issubset(valid_ids):
                error = "One or more selected subjects are invalid or inactive."

            if error is None:
                current_rows = (
                    db.session.query(TeacherSubject)
                    .join(
                        Subject,
                        Subject.id == TeacherSubject.subject_id,
                    )
                    .filter(
                        TeacherSubject.teacher_id == teacher.id,
                        TeacherSubject.semester == semester,
                        Subject.college_id == college.id,
                        Subject.program_id == selected_program.id,
                    )
                    .all()
                )

                existing_ids = {row.subject_id for row in current_rows}

                try:
                    # Modify only this teacher + program + semester scope.
                    for row in current_rows:
                        if row.subject_id not in requested_ids:
                            db.session.delete(row)

                    for subject_id in requested_ids - existing_ids:
                        db.session.add(
                            TeacherSubject(
                                teacher_id=teacher.id,
                                subject_id=subject_id,
                                semester=semester,
                            )
                        )

                    db.session.commit()

                    flash(
                        "Teacher assignments updated successfully.",
                        "success",
                    )

                    return redirect(
                        url_for(
                            "college_admin.assign_teacher_subjects",
                            teacher_id=teacher.id,
                            department_id=selected_department.id,
                            program_id=selected_program.id,
                            semester=semester,
                        )
                    )

                except IntegrityError:
                    db.session.rollback()
                    error = "Could not save these assignments. Please check for duplicates."
                except Exception:
                    db.session.rollback()
                    error = "Unexpected error while saving assignments."

            assigned_ids = requested_ids

    elif selected_program:
        if semester < 1 or semester > selected_program.total_semesters:
            semester = 1

        subjects = (
            Subject.query
            .filter_by(
                college_id=college.id,
                program_id=selected_program.id,
                is_active=True,
            )
            .order_by(Subject.name.asc())
            .all()
        )

        current_rows = (
            db.session.query(TeacherSubject)
            .join(
                Subject,
                Subject.id == TeacherSubject.subject_id,
            )
            .filter(
                TeacherSubject.teacher_id == teacher.id,
                TeacherSubject.semester == semester,
                Subject.college_id == college.id,
                Subject.program_id == selected_program.id,
            )
            .all()
        )

        assigned_ids = {row.subject_id for row in current_rows}

    return render_template(
        "college_admin/assign_subjects.html",
        college=college,
        teacher=teacher,
        departments=departments,
        programs=programs,
        selected_department_id=department_id,
        selected_program_id=program_id,
        selected_semester=semester,
        selected_program=selected_program,
        subjects=subjects,
        assigned=assigned_ids,
        error=error,
    )

# ---------------------------------------------------------
# DEPARTMENT MANAGEMENT
# ---------------------------------------------------------

@bp.route("/departments")
@college_admin_required
def departments():
    membership, college = _college_context()

    departments = Department.query.filter_by(
        college_id=college.id
    ).order_by(Department.name.asc()).all()

    return render_template(
        "college_admin/departments.html",
        college=college,
        membership=membership,
        departments=departments,
    )


@bp.route("/departments/add", methods=["GET", "POST"])
@college_admin_required
def add_department():
    membership, college = _college_context()

    values = _department_form_values()
    errors = {}

    if request.method == "POST":
        errors = _validate_department(values, college.id)

        if not errors:
            department = Department(
                college_id=college.id,
                name=values["name"],
                code=values["code"],
                description=values["description"] or None,
            )

            db.session.add(department)

            try:
                db.session.commit()
                flash("Department created successfully.", "success")
                return redirect(url_for("college_admin.departments"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = (
                    "Department code or name already exists."
                )

    return render_template(
        "college_admin/department_form.html",
        college=college,
        mode="add",
        values=values,
        errors=errors,
    )


@bp.route("/departments/<int:department_id>/edit", methods=["GET", "POST"])
@college_admin_required
def edit_department(department_id):
    membership, college = _college_context()
    department = _load_department(college.id, department_id)

    values = _department_form_values(department)
    errors = {}

    if request.method == "POST":
        errors = _validate_department(
            values, college.id, department
        )

        if not errors:
            department.name = values["name"]
            department.code = values["code"]
            department.description = values["description"] or None

            try:
                db.session.commit()
                flash("Department updated successfully.", "success")
                return redirect(url_for("college_admin.departments"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = (
                    "Department code or name already exists."
                )

    return render_template(
        "college_admin/department_form.html",
        college=college,
        mode="edit",
        values=values,
        errors=errors,
    )


@bp.route(
    "/departments/<int:department_id>/toggle",
    methods=["POST"],
)
@college_admin_required
def toggle_department(department_id):
    membership, college = _college_context()
    department = _load_department(college.id, department_id)

    department.is_active = not department.is_active

    db.session.commit()

    flash(
        "Department activated successfully."
        if department.is_active
        else "Department deactivated successfully.",
        "success",
    )

    return redirect(url_for("college_admin.departments"))

@bp.route("/programs")
@college_admin_required
def programs():
    membership, college = _college_context()

    programs = Program.query.filter_by(
        college_id=college.id
    ).join(Department).order_by(
        Department.name.asc(),
        Program.name.asc()
    ).all()

    return render_template(
        "college_admin/programs.html",
        college=college,
        membership=membership,
        programs=programs,
    )

@bp.route("/programs/add", methods=["GET", "POST"])
@college_admin_required
def add_program():
    membership, college = _college_context()

    departments = Department.query.filter_by(
        college_id=college.id,
        is_active=True,
    ).order_by(Department.name.asc()).all()

    values = _program_form_values()
    errors = {}

    if request.method == "POST":
        errors = _validate_program(values, college.id)

        if not errors:
            program = Program(
                college_id=college.id,
                department_id=int(values["department_id"]),
                name=values["name"],
                code=values["code"],
                qualification=values["qualification"] or None,
                total_semesters=int(values["total_semesters"]),
                duration_years=(
                    int(values["duration_years"])
                    if values["duration_years"] else None
                ),
            )

            db.session.add(program)

            try:
                db.session.commit()
                flash("Program created successfully.", "success")
                return redirect(url_for("college_admin.programs"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = "This program code already exists."

    return render_template(
        "college_admin/program_form.html",
        college=college,
        departments=departments,
        mode="add",
        values=values,
        errors=errors,
    )

@bp.route("/programs/<int:program_id>/edit", methods=["GET", "POST"])
@college_admin_required
def edit_program(program_id):
    membership, college = _college_context()
    program = _load_program(college.id, program_id)

    departments = Department.query.filter(
        Department.college_id == college.id,
        db.or_(
            Department.is_active.is_(True),
            Department.id == program.department_id,
        ),
    ).order_by(Department.name.asc()).all()

    values = _program_form_values(program)
    errors = {}

    if request.method == "POST":
        errors = _validate_program(values, college.id, program)

        if not errors:
            program.department_id = int(values["department_id"])
            program.name = values["name"]
            program.code = values["code"]
            program.qualification = values["qualification"] or None
            program.total_semesters = int(values["total_semesters"])
            program.duration_years = (
                int(values["duration_years"])
                if values["duration_years"] else None
            )

            try:
                db.session.commit()
                flash("Program updated successfully.", "success")
                return redirect(url_for("college_admin.programs"))

            except IntegrityError:
                db.session.rollback()
                errors["form"] = "This program code already exists."

    return render_template(
        "college_admin/program_form.html",
        college=college,
        departments=departments,
        mode="edit",
        values=values,
        errors=errors,
    )

@bp.route(
    "/programs/<int:program_id>/toggle",
    methods=["POST"],
)
@college_admin_required
def toggle_program(program_id):
    membership, college = _college_context()
    program = _load_program(college.id, program_id)

    if not program.is_active:
        department = Department.query.filter_by(
            id=program.department_id,
            college_id=college.id,
            is_active=True,
        ).first()

        if not department:
            flash(
                "Activate the department before activating this program.",
                "warning",
            )
            return redirect(url_for("college_admin.programs"))

    program.is_active = not program.is_active
    db.session.commit()

    flash(
        "Program activated successfully."
        if program.is_active
        else "Program deactivated successfully.",
        "success",
    )

    return redirect(url_for("college_admin.programs"))
