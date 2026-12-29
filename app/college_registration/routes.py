
"""Public college registration routes."""

import csv
from functools import lru_cache
from pathlib import Path

from flask import flash, jsonify, redirect, render_template, request, url_for

from app.college_registration import bp
from app.college_registration.forms import CollegeRegistrationForm
from app.services.college_registration_service import (
    CollegeRegistrationError,
    submit_college_registration,
)


DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "all_institutions.csv"
)


@lru_cache(maxsize=1)
def load_institutions():
    """Load the institution directory once and cache it in memory."""

    institutions = []

    if not DATASET_PATH.exists():
        return institutions

    with DATASET_PATH.open(
        mode="r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        for row in reader:
            name = (row.get("name") or "").strip()

            if not name:
                continue

            institutions.append({
                "name": name,
                "aishe_code": (row.get("aisheCode") or "").strip(),
                "address": (row.get("address1") or "").strip(),
                "state": (row.get("stateName") or "").strip(),
                "district": (row.get("districtName") or "").strip(),
                "institution_type": (
                    row.get("institutionType") or ""
                ).strip(),
                "category": (
                    row.get("institutionCategory") or ""
                ).strip(),
                "university": (
                    row.get("universityName") or ""
                ).strip(),
                "search_name": name.casefold(),
            })

    return institutions


@bp.route("/institutions")
def search_institutions():
    """Search institutions by name, location or type."""

    query = request.args.get("q", "").strip().casefold()

    if len(query) < 2:
        return jsonify({"results": []})

    query = query[:100]
    matches = []

    for institution in load_institutions():
        name = institution["search_name"]
        district = institution["district"].casefold()
        state = institution["state"].casefold()
        address = institution["address"].casefold()
        institution_type = institution["institution_type"].casefold()
        category = institution["category"].casefold()
        university = institution["university"].casefold()

        is_university = (
            "university" in institution_type
            or category == "universities"
        )

        if query in name:
            if is_university:
                priority = 0
            elif name.startswith(query):
                priority = 1
            else:
                priority = 2
        elif query in district:
            priority = 3
        elif query in address:
            priority = 4
        elif query in institution_type:
            priority = 5
        elif query in state:
            priority = 6
        elif query in university:
            priority = 7
        else:
            continue

        matches.append((priority, name, institution))

    matches.sort(key=lambda item: (item[0], item[1]))

    return jsonify({
        "results": [
            {
                "name": item["name"],
                "aishe_code": item["aishe_code"],
                "address": item["address"],
                "state": item["state"],
                "district": item["district"],
                "institution_type": item["institution_type"],
                "category": item["category"],
                "university": item["university"],
            }
            for _, _, item in matches[:10]
        ]
    })


@bp.route("/", methods=["GET", "POST"])
def register_college():
    form = CollegeRegistrationForm()

    if form.validate_on_submit():
        try:
            submit_college_registration(form.data)
        except (CollegeRegistrationError, ValueError) as exc:
            flash(str(exc), "danger")
        else:
            flash(
                "Your college application has been submitted successfully.",
                "success",
            )
            return redirect(url_for("college_registration.success"))

    return render_template(
        "college_registration/register.html",
        form=form,
    )


@bp.route("/success")
def success():
    return render_template("college_registration/success.html")
