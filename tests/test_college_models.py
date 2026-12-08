import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import College, CollegeMembership, CollegeSettings, User
from app.services.user_service import create_admin, create_student


def test_college_defaults_to_pending(app):
    college = College(name="CampusIQ Demo College", slug="campusiq-demo")
    db.session.add(college)
    db.session.commit()

    assert college.id is not None
    assert college.status == "pending"


def test_college_slug_must_be_unique(app):
    db.session.add_all([
        College(name="College One", slug="same-slug"),
        College(name="College Two", slug="same-slug"),
    ])

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_college_membership_links_user_and_college(app):
    user = create_admin("admin.one", "Sample-Pass-123", "Admin One")
    college = College(name="Demo College", slug="demo-college")
    db.session.add(college)
    db.session.flush()

    membership = CollegeMembership(
        user_id=user.id,
        college_id=college.id,
        role="college_admin",
    )
    db.session.add(membership)
    db.session.commit()

    assert membership.id is not None
    assert membership.status == "active"


def test_duplicate_user_college_membership_rejected(app):
    user = create_admin("admin.one", "Sample-Pass-123", "Admin One")
    college = College(name="Demo College", slug="demo-college")
    db.session.add(college)
    db.session.flush()

    db.session.add_all([
        CollegeMembership(user_id=user.id, college_id=college.id, role="college_admin"),
        CollegeMembership(user_id=user.id, college_id=college.id, role="hod"),
    ])

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_college_setting_stores_json_value(app):
    college = College(name="Demo College", slug="demo-college")
    db.session.add(college)
    db.session.flush()

    setting = CollegeSettings(
        college_id=college.id,
        setting_key="attendance_rules",
        setting_value={"minimum_percentage": 75},
    )
    db.session.add(setting)
    db.session.commit()

    assert setting.setting_value["minimum_percentage"] == 75


def test_duplicate_college_setting_key_rejected(app):
    college = College(name="Demo College", slug="demo-college")
    db.session.add(college)
    db.session.flush()

    db.session.add_all([
        CollegeSettings(college_id=college.id, setting_key="grading", setting_value={"max": 30}),
        CollegeSettings(college_id=college.id, setting_key="grading", setting_value={"max": 40}),
    ])

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()
