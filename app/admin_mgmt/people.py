"""Teacher Management and Student Management (same code, parameterised by kind)."""
import math

from flask import abort, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from . import services as S
from .blueprint import bp
from .compat import db, get_user
from .validators import clean, validate_person


def _load(kind, pid):
    profile = db.session.get(S.KINDS[kind]["model"], pid)
    if profile is None:
        abort(404)
    user = get_user(profile)
    if user is None:
        abort(404)
    return profile, user


def _form_data(fields):
    return {f[0]: clean(request.form.get(f[0])) for f in fields}


def _register(kind):
    cfg = S.KINDS[kind]

    def list_view():
        q = clean(request.args.get("q"))[:100]
        status = request.args.get("status", "all")
        if status not in ("all", "active", "inactive"):
            status = "all"
        rows = S.list_people(kind, q, status)
        pages = max(1, math.ceil(len(rows) / S.PER_PAGE))
        page = min(max(request.args.get("page", 1, type=int), 1), pages)
        rows = rows[(page - 1) * S.PER_PAGE: page * S.PER_PAGE]
        visible = {f[0] for f in S.visible_fields(kind)}
        columns = [(c, S.label(kind, c)) for c in cfg["columns"] if c in visible]
        return render_template("admin_mgmt/people_list.html", kind=kind, cfg=cfg, rows=rows,
                               columns=columns, q=q, status=status, page=page, pages=pages)

    def detail_view(pid):
        profile, user = _load(kind, pid)
        subjects = S.teacher_subject_names([profile.id]).get(profile.id, []) if kind == "teachers" else []
        values = S.person_values(kind, profile, user)
        fields = [(f[0], f[1]) for f in S.visible_fields(kind)]
        return render_template("admin_mgmt/people_detail.html", kind=kind, cfg=cfg, pid=profile.id,
                               values=values, fields=fields, active=S.is_active(user), subjects=subjects)

    def add_view():
        fields = S.visible_fields(kind)
        values, errors = {}, {}
        if request.method == "POST":
            values = _form_data(fields)
            password = request.form.get("password", "")
            errors = validate_person(values, fields, password, creating=True)
            if not errors:
                errors = S.unique_errors(kind, values)
            if not errors:
                try:
                    S.create_person(kind, values, password)
                except ValueError as exc:  # your model/service rules (incl. UserCreationError)
                    errors["form"] = str(exc)
                except IntegrityError:
                    errors["form"] = "Could not save: a duplicate or invalid value was rejected by the database."
                except Exception:
                    db.session.rollback()
                    errors["form"] = "Unexpected error while saving. Nothing was changed."
                else:
                    flash(f"{cfg['singular']} created successfully.", "success")
                    return redirect(url_for(f"admin_mgmt.{kind}_list"))
        return render_template("admin_mgmt/people_form.html", kind=kind, cfg=cfg, fields=fields,
                               values=values, errors=errors, mode="add", pid=None)

    def edit_view(pid):
        profile, user = _load(kind, pid)
        fields = S.visible_fields(kind)
        values, errors = S.person_values(kind, profile, user), {}
        if request.method == "POST":
            values = _form_data(fields)
            password = request.form.get("password", "")
            errors = validate_person(values, fields, password, creating=False)
            if not errors:
                errors = S.unique_errors(kind, values, exclude_profile_id=profile.id, exclude_user_id=user.id)
            if not errors:
                try:
                    S.update_person(kind, profile, user, values, password)
                except ValueError as exc:  # your model validators
                    errors["form"] = str(exc)
                except IntegrityError:
                    errors["form"] = "Could not save: a duplicate or invalid value was rejected by the database."
                except Exception:
                    errors["form"] = "Unexpected error while saving. Nothing was changed."
                else:
                    flash(f"{cfg['singular']} updated successfully.", "success")
                    return redirect(url_for(f"admin_mgmt.{kind}_detail", pid=profile.id))
        return render_template("admin_mgmt/people_form.html", kind=kind, cfg=cfg, fields=fields,
                               values=values, errors=errors, mode="edit", pid=profile.id)

    def toggle_view(pid):
        profile, user = _load(kind, pid)
        new_state = not S.is_active(user)
        try:
            ok = S.set_status(profile, user, new_state)
        except Exception:
            ok = None
        if ok:
            flash(f"{cfg['singular']} {'activated' if new_state else 'deactivated'}.", "success")
        elif ok is False:
            flash("Your User model has no is_active/active column, so status cannot be changed.", "danger")
        else:
            flash("Could not change status. Nothing was changed.", "danger")
        return redirect(url_for(f"admin_mgmt.{kind}_list"))

    def rule(path, name, func, methods=("GET",)):
        func.__name__ = f"{kind}_{name}"
        bp.add_url_rule(f"/{kind}{path}", endpoint=f"{kind}_{name}", view_func=func, methods=list(methods))

    rule("", "list", list_view)
    rule("/add", "add", add_view, ("GET", "POST"))
    rule("/<int:pid>", "detail", detail_view)
    rule("/<int:pid>/edit", "edit", edit_view, ("GET", "POST"))
    rule("/<int:pid>/toggle", "toggle", toggle_view, ("POST",))


for _kind in S.KINDS:
    _register(_kind)
