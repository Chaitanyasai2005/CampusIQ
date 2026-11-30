"""CSRF for the Admin management pages.

Your app already enables Flask-WTF's global CSRFProtect (app/extensions.py ->
csrf.init_app), which checks EVERY POST. Stage D therefore does not add a second
CSRF mechanism: forms simply carry the standard `csrf_token` field, exactly like
your logout form in base.html. Tests turn CSRF off/on with WTF_CSRF_ENABLED.
"""
from flask_wtf.csrf import generate_csrf
from markupsafe import Markup, escape


def csrf_fields():
    """Hidden input for every Stage D form."""
    return Markup(f'<input type="hidden" name="csrf_token" value="{escape(generate_csrf())}">')
