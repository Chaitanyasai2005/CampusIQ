"""Small helpers for the auth blueprint."""
from urllib.parse import urlparse

from flask import url_for


def dashboard_url_for(user):
    """Each role has a blueprint with the same name and a 'dashboard' route."""
    return url_for(f"{user.role}.dashboard")


def is_safe_redirect_url(target):
    """Allow only local paths such as /admin/ (blocks open redirects)."""
    if not target or not isinstance(target, str):
        return False
    if not target.startswith("/") or target.startswith("//"):
        return False
    if "\\" in target or "\n" in target or "\r" in target:
        return False
    parts = urlparse(target)
    return not parts.scheme and not parts.netloc
