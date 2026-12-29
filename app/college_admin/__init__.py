
"""College Admin blueprint."""

from flask import Blueprint

bp = Blueprint(
    "college_admin",
    __name__,
    url_prefix="/college-admin",
)

from app.college_admin import routes  # noqa: E402,F401
