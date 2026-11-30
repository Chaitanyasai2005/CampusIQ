"""Create an admin account safely from the command line.

Usage (from the project root, virtual environment active):
    python scripts/create_admin.py

The password is typed at a hidden prompt. It is never written in code, never
passed on the command line, and only its hash is stored in the database.
"""
import getpass
import os
import sys

# Allow "python scripts/create_admin.py" to find the app package.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.exc import OperationalError, ProgrammingError  # noqa: E402

from app import create_app  # noqa: E402
from app.models.user import Role, User  # noqa: E402
from app.services.user_service import create_admin  # noqa: E402


def main(app=None):
    app = app or create_app()
    with app.app_context():
        try:
            existing = User.query.filter_by(role=Role.ADMIN).count()
        except (OperationalError, ProgrammingError):
            print(
                "Could not read the users table. Make sure MySQL is running "
                "and the migration has been applied (flask --app run db upgrade)."
            )
            return 1

        if existing:
            answer = input(
                f"{existing} admin account(s) already exist. "
                "Create another? [y/N]: "
            ).strip().lower()
            if answer != "y":
                print("Cancelled. No account was created.")
                return 0

        username = input("Admin username: ")
        full_name = input("Full name: ")
        email = input("Email (optional, press Enter to skip): ")
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match. No account was created.")
            return 1

        try:
            user = create_admin(username, password, full_name, email or None)
        except ValueError as exc:
            print(f"Could not create admin: {exc}")
            return 1

        print(f"Admin account '{user.username}' created successfully.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
