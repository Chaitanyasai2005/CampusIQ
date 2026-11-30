"""Subject Management and Teacher-Subject Assignment."""
from flask import abort, flash, redirect, render_template, request, url_for
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from . import services as S
from .blueprint import bp
from .compat import Teacher, db, get_user
from .models import Subject, TeacherSubject
from .validators import clean, validate_subject


def _subject_or_404(sid):
    subject = db.session.get(Subject, sid)
    if subject is None:
        abort(404)
    return subject


@bp.route("/subjects")
def subjects_list():
    subjects = db.session.query(Subject).order_by(Subject.name).all()
    counts = dict(db.session.query(TeacherSubject.subject_id, func.count(TeacherSubject.id))
                  .group_by(TeacherSubject.subject_id).all())
    return render_template("admin_mgmt/subjects_list.html", subjects=subjects, counts=counts)


def _subject_form(subject=None):
    values = {"name": subject.name, "code": subject.code, "description": subject.description or ""} if subject else {}
    errors = {}
    if request.method == "POST":
        values = {k: clean(request.form.get(k)) for k in ("name", "code", "description")}
        values["code"] = values["code"].upper()
        errors = validate_subject(values["name"], values["code"], values["description"])
        if not errors:
            errors = S.subject_unique_errors(values["name"], values["code"], subject.id if subject else None)
        if not errors:
            try:
                target = subject or Subject(is_active=True)
                target.name, target.code, target.description = values["name"], values["code"], values["description"] or None
                db.session.add(target)
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors["form"] = "Duplicate subject name or code."
            except Exception:
                db.session.rollback()
                errors["form"] = "Unexpected error while saving. Nothing was changed."
            else:
                flash("Subject saved.", "success")
                return redirect(url_for("admin_mgmt.subjects_list"))
    return render_template("admin_mgmt/subject_form.html", values=values, errors=errors,
                           mode="edit" if subject else "add", sid=subject.id if subject else None)


@bp.route("/subjects/add", methods=["GET", "POST"])
def subjects_add():
    return _subject_form()


@bp.route("/subjects/<int:sid>/edit", methods=["GET", "POST"])
def subjects_edit(sid):
    return _subject_form(_subject_or_404(sid))


@bp.route("/subjects/<int:sid>/toggle", methods=["POST"])
def subjects_toggle(sid):
    subject = _subject_or_404(sid)
    try:
        subject.is_active = not subject.is_active
        db.session.commit()
        flash(f"Subject {'activated' if subject.is_active else 'deactivated'}.", "success")
    except Exception:
        db.session.rollback()
        flash("Could not change subject status.", "danger")
    return redirect(url_for("admin_mgmt.subjects_list"))


@bp.route("/assignments")
def assignments():
    teachers = db.session.query(Teacher).order_by(Teacher.id).all()
    names = S.teacher_subject_names([t.id for t in teachers])
    rows = []
    for t in teachers:
        user = get_user(t)
        if user is None:
            continue
        rows.append({"id": t.id, "name": S.display_name(t, user),
                     "active": S.is_active(user), "subjects": names.get(t.id, [])})
    return render_template("admin_mgmt/assignments.html", rows=rows)


@bp.route("/teachers/<int:tid>/subjects", methods=["GET", "POST"])
def teacher_subjects(tid):
    teacher = db.session.get(Teacher, tid)
    if teacher is None:
        abort(404)
    user = get_user(teacher)
    name = S.display_name(teacher, user)
    assigned = S.assigned_subject_ids(tid)
    error = None
    if request.method == "POST":
        try:
            requested = {int(x) for x in request.form.getlist("subject_ids")}
            added, removed = S.set_assignments(tid, requested)
        except ValueError:
            error = "One or more selected subjects are invalid or inactive."
        except Exception:
            error = "Unexpected error while saving. Nothing was changed."
        else:
            flash(f"Assignments updated ({added} added, {removed} removed).", "success")
            return redirect(url_for("admin_mgmt.assignments"))
        assigned = {int(x) for x in request.form.getlist("subject_ids") if x.isdigit()}
    subjects = [s for s in db.session.query(Subject).order_by(Subject.name).all()
                if s.is_active or s.id in assigned]
    return render_template("admin_mgmt/assign_form.html", teacher_id=tid, teacher_name=name,
                           subjects=subjects, assigned=assigned, error=error)
