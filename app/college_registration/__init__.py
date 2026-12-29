"""Public college registration blueprint."""

from flask import Blueprint

bp = Blueprint(
    "college_registration",
    __name__,
    url_prefix="/college-registration",
)

from app.college_registration import routes  # noqa: E402,F401