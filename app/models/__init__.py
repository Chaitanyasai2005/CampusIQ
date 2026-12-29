"""Database models live in this package.

Every model module must be imported here so that Flask-Migrate can see it.
"""
from app.models.user import Role, User  # noqa: F401
from app.models.teacher import Teacher  # noqa: F401
from app.models.student import Student  # noqa: F401

# Academic records are additive and registered for create_all / Flask-Migrate.
from app.academic.models import AcademicRecord  # noqa: F401,E402

# CampusIQ multi-college foundation models.
from app.models.college import College, CollegeMembership, CollegeSettings  # noqa: F401,E402
from app.models.college_registration import CollegeRegistration  # noqa: F401,E402
from app.models.academic_structure import Department, Program  # noqa: F401
