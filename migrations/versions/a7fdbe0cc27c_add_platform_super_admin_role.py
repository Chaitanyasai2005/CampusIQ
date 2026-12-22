
"""Add platform super admin role.

Revision ID: a7fdbe0cc27c
Revises: 6125e399d7a2
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a7fdbe0cc27c"
down_revision = "6125e399d7a2"
branch_labels = None
depends_on = None


def upgrade():
    # Allow the new platform-level role while preserving existing roles.
    op.drop_constraint(
        "ck_users_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'teacher', 'student', 'platform_super_admin')",
    )

    # Platform super admins must have a username.
    op.create_check_constraint(
        "ck_users_platform_super_admin_has_username",
        "users",
        "role <> 'platform_super_admin' OR username IS NOT NULL",
    )


def downgrade():
    # Never silently remove or invalidate existing platform super admin accounts.
    connection = op.get_bind()
    result = connection.execute(
        sa.text(
            "SELECT COUNT(*) FROM users "
            "WHERE role = 'platform_super_admin'"
        )
    )
    platform_admin_count = result.scalar()

    if platform_admin_count:
        raise RuntimeError(
            "Cannot downgrade: platform super admin accounts exist. "
            "Handle these accounts explicitly before downgrading."
        )

    op.drop_constraint(
        "ck_users_platform_super_admin_has_username",
        "users",
        type_="check",
    )

    op.drop_constraint(
        "ck_users_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'teacher', 'student')",
    )
