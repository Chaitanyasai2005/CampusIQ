"""Server-side validation for the Admin management forms.

Identity rules (Teacher ID, Roll number, email, password) are NOT re-implemented here:
they call YOUR existing model normalizers, so the admin pages enforce exactly the same
rules as the models, the login pages and scripts/create_*.py. Nothing is weakened.
Stage D adds only a few extra display-safety checks (no < > in text, length caps).
"""
import re

PHONE_RE = re.compile(r"^\+?[0-9][0-9 \-]{6,14}$")
CODE_RE = re.compile(r"^[A-Za-z0-9_\-]{2,20}$")
SUBJECT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 &.,()+#/\-]{1,99}$")
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(value):
    """Strip whitespace and control characters; cap absurd input length."""
    return _CTRL.sub("", str(value or "")).strip()[:500]


def _project_rule(normalizer_name):
    """Wrap one of your existing normalize_* functions as a rule returning an error or None."""
    def rule(value):
        from . import compat  # lazy: keeps this module importable without the app
        try:
            getattr(compat, normalizer_name)(value)
        except ValueError as exc:
            return str(exc)
        return None
    return rule


def _full_name(v):
    if not 2 <= len(v) <= 120 or re.search(r"[<>]", v):
        return "Full name must be 2-120 characters and must not contain < or >."


def _department(v):
    if len(v) > 100 or re.search(r"[<>]", v):
        return "Department must be at most 100 characters and must not contain < or >."


def _phone(v):
    if not PHONE_RE.match(v):
        return "Enter a valid phone number (7-15 digits, optional +)."


def _semester(v):
    if not v.isdigit() or not 1 <= int(v) <= 10:
        return "Semester must be a number between 1 and 10."


RULES = {
    "full_name": _full_name,
    "email": _project_rule("normalize_email"),            # your User rule
    "employee_id": _project_rule("normalize_teacher_id"),  # your Teacher.teacher_id rule
    "roll_number": _project_rule("normalize_roll_number"),  # your Student.roll_number rule
    "department": _department,
    "phone": _phone,
    "semester": _semester,
}


def validate_password(password):
    """Your existing password policy (8-128 chars, at least one letter and one digit)."""
    from . import compat
    try:
        compat.validate_password_strength(password or "")
    except ValueError as exc:
        return str(exc)
    return None


def validate_person(data, fields, password="", creating=True):
    """
    data   : {canonical_name: cleaned string}
    fields : [(canonical, label, required, input_type), ...]
    Returns {field_name: error message}; an empty dict means valid.
    """
    errors = {}
    for canon, label, required, _ in fields:
        value = data.get(canon, "")
        if not value:
            if required:
                errors[canon] = f"{label} is required."
            continue
        rule = RULES.get(canon)
        error = rule(value) if rule else None
        if error:
            errors[canon] = error
    if creating or password:
        error = validate_password(password)
        if error:
            errors["password"] = error
    return errors


def validate_subject(name, code, description):
    errors = {}
    if not SUBJECT_NAME_RE.match(name):
        errors["name"] = "Subject name must be 2-100 characters (letters, digits, spaces and & . , ( ) + # / -)."
    if not CODE_RE.match(code):
        errors["code"] = "Code must be 2-20 characters: letters, digits, _ - only."
    if len(description) > 255:
        errors["description"] = "Description must be at most 255 characters."
    return errors
