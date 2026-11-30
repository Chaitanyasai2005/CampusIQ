"""Create SYNTHETIC demo teacher and student accounts for local testing.

Usage (from the project root, virtual environment active):
    python scripts/create_demo_users.py

These accounts are fake. Never use them for real students or in production.
The password is typed at a hidden prompt and only its hash is stored.
Demo logins:  teacher ID DEMOT001   |   roll number DEMO25S001
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.exc import OperationalError, ProgrammingError  # noqa: E402

from app import create_app  # noqa: E402
from app.services.user_service import (  # noqa: E402
    UserCreationError,
    create_student,
    create_teacher,
)

ACCOUNTS = [
    ("teacher", create_teacher, {
        "teacher_id": "DEMOT001",
        "full_name": "Demo Teacher (synthetic)",
        "department": "Demo Department",
    }),
    ("student", create_student, {
        "roll_number": "DEMO25S001",
        "full_name": "Demo Student (synthetic)",
    }),
]


def main(app=None):
    if os.environ.get("APP_ENV") == "production":
        print("Refusing to create demo accounts when APP_ENV=production.")
        return 1

    app = app or create_app()
    with app.app_context():
        print("This creates SYNTHETIC demo accounts for local testing only.")
        password = getpass.getpass("Password for the demo accounts: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match. No accounts were created.")
            return 1

        try:
            for label, create, details in ACCOUNTS:
                try:
                    create(password=password, **details)
                    print(f"Created demo {label}.")
                except UserCreationError as exc:
                    print(f"Skipped demo {label}: {exc}")
                except ValueError as exc:
                    print(f"Could not create demo {label}: {exc}")
                    return 1
        except (OperationalError, ProgrammingError):
            print("Could not reach the users tables. Is MySQL running and migrated?")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
