"""Unit tests for Stage D validation. No database needed.

Identity rules come from YOUR existing normalizers (roll number, teacher ID, email,
password), so these tests also prove Stage D does not weaken them.
"""
from app.admin_mgmt import validators as v

TEACHER_FIELDS = [
    ("full_name", "Full name", True, "text"),
    ("employee_id", "Teacher ID", True, "text"),
    ("email", "Email", False, "email"),
    ("department", "Department", False, "text"),
]
STUDENT_FIELDS = [
    ("full_name", "Full name", True, "text"),
    ("roll_number", "Roll number", True, "text"),
    ("email", "Email", False, "email"),
]
PW = "Sample-Pass-123"


def test_valid_teacher_passes():
    data = {"full_name": "Asha Rao", "employee_id": "T100", "email": "asha@example.test", "department": "MCA"}
    assert v.validate_person(data, TEACHER_FIELDS, PW) == {}


def test_valid_student_passes_with_your_roll_format():
    data = {"full_name": "Ravi Kumar", "roll_number": "25FFMCA006"}
    assert v.validate_person(data, STUDENT_FIELDS, PW) == {}


def test_required_fields_reported():
    errors = v.validate_person({}, TEACHER_FIELDS, PW)
    assert {"full_name", "employee_id"} <= set(errors)
    assert "email" not in errors  # email is optional in your models


def test_roll_number_follows_your_existing_rule():
    # Your Student model: 6-20 letters/digits only (case-insensitive, no hyphen/slash/space).
    for bad in ("SDT-R1", "MCA/001", "AB 12345", "AB123", "A" * 21, "25FFMCA00!"):
        assert "roll_number" in v.validate_person(
            {"full_name": "Ravi Kumar", "roll_number": bad}, STUDENT_FIELDS, PW), bad
    for good in ("25FFMCA006", "sd25mca001", "ABC123"):
        assert v.validate_person({"full_name": "Ravi Kumar", "roll_number": good}, STUDENT_FIELDS, PW) == {}, good


def test_teacher_id_follows_your_existing_rule():
    for bad in ("T!", "AB", "x" * 21, "T 01"):
        assert "employee_id" in v.validate_person({"full_name": "Asha Rao", "employee_id": bad}, TEACHER_FIELDS, PW), bad
    for good in ("T001", "SDTEACH01", "t-02_a"):
        assert v.validate_person({"full_name": "Asha Rao", "employee_id": good}, TEACHER_FIELDS, PW) == {}, good


def test_email_uses_your_rule():
    base = {"full_name": "Asha Rao", "employee_id": "T100"}
    assert "email" in v.validate_person(dict(base, email="not-an-email"), TEACHER_FIELDS, PW)
    assert v.validate_person(dict(base, email="a@example.test"), TEACHER_FIELDS, PW) == {}


def test_password_uses_your_policy():
    for bad in ("short1", "allletters", "12345678", "", "x" * 129 + "1"):
        assert v.validate_password(bad), bad
    assert v.validate_password(PW) is None


def test_password_optional_on_edit_but_checked_if_given():
    data = {"full_name": "Asha Rao", "employee_id": "T100"}
    assert v.validate_person(data, TEACHER_FIELDS, "", creating=False) == {}
    assert "password" in v.validate_person(data, TEACHER_FIELDS, "weak", creating=False)
    assert "password" in v.validate_person(data, TEACHER_FIELDS, "", creating=True)


def test_full_name_and_department_reject_angle_brackets():
    data = {"full_name": "<script>", "employee_id": "T100", "department": "<b>x</b>"}
    errors = v.validate_person(data, TEACHER_FIELDS, PW)
    assert {"full_name", "department"} <= set(errors)


def test_subject_validation():
    assert v.validate_subject("Java", "JAVA", "") == {}
    assert "name" in v.validate_subject("J", "JAVA", "")
    assert "name" in v.validate_subject("<b>x</b>", "JAVA", "")
    assert v.validate_subject("C++ & Data Structures", "CPP", "") == {}
    assert "code" in v.validate_subject("Java", "J A", "")
    assert "description" in v.validate_subject("Java", "JAVA", "x" * 256)


def test_clean_strips_control_chars_and_whitespace():
    assert v.clean("  hi\x00 there \n") == "hi there"
    assert v.clean(None) == ""
    assert len(v.clean("a" * 10000)) == 500
