
"""Create a Platform Super Admin account safely from the command line.

Run from the project root:
    python scripts/create_platform_super_admin.py

Passwords are entered using a hidden prompt and are never stored in plain text.
"""

import getpass
import os
import sys

# Allow the script to import the application package.
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)

from sqlalchemy.exc import OperationalError, ProgrammingError  # noqa: E402

from app import create_app  # noqa: E402
from app.models.user import Role, User  # noqa: E402
from app.services.user_service import (  # noqa: E402
    UserCreationError,
    create_platform_super_admin,
)


def main(app=None):
    app = app or create_app()

    with app.app_context():
        try:
            existing = User.query.filter_by(
                role=Role.PLATFORM_SUPER_ADMIN
            ).count()
        except (OperationalError, ProgrammingError):
            print(
                "Could not read the users table. Check MySQL and ensure "
                "database migrations are applied."
            )
            return 1

        if existing:
            answer = input(
                f"{existing} platform super admin account(s) already exist. "
                "Create another? [y/N]: "
            ).strip().lower()

            if answer != "y":
                print("Cancelled. No account was created.")
                return 0

        username = input("Platform Super Admin username: ")
        full_name = input("Full name: ")
        email = input("Email (optional, press Enter to skip): ")

        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match. No account was created.")
            return 1

        try:
            user = create_platform_super_admin(
                username,
                password,
                full_name,
                email or None,
            )
        except (ValueError, UserCreationError) as exc:
            print(f"Could not create platform super admin: {exc}")
            return 1

        print(
            f"Platform Super Admin account '{user.username}' "
            "created successfully."
        )
        return 0


if __name__ == "__main__":
    sys.exit(main())
