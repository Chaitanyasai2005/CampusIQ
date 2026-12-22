"""Platform Super Admin blueprint."""

from flask import Blueprint

bp = Blueprint(
    "platform_super_admin",
    __name__,
    url_prefix="/platform-super-admin",
)

from app.platform_super_admin import routes  # noqa: E402,F401