
"""Add college registration and college admin role

Revision ID: 43d604c2540f
Revises: a7fdbe0cc27c
Create Date: 2026-12-22 09:54:34.098040
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "43d604c2540f"
down_revision = "a7fdbe0cc27c"
branch_labels = None
depends_on = None


def upgrade():
    # Create college registration applications table.
    op.create_table(
        "college_registrations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("college_name", sa.String(length=180), nullable=False),
        sa.Column("institution_type", sa.String(length=80), nullable=True),
        sa.Column("affiliation", sa.String(length=180), nullable=True),
        sa.Column("college_email", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("website", sa.String(length=255), nullable=True),
        sa.Column("admin_username", sa.String(length=64), nullable=False),
        sa.Column("admin_full_name", sa.String(length=120), nullable=False),
        sa.Column("admin_email", sa.String(length=120), nullable=False),
        sa.Column("admin_password_hash", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("review_note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_college_registrations_status",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Allow the new college_admin role.
    op.drop_constraint(
        "ck_users_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'teacher', 'student', "
        "'platform_super_admin', 'college_admin')",
    )


def downgrade():
    # Restore the previous role constraint.
    op.drop_constraint(
        "ck_users_role",
        "users",
        type_="check",
    )

    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('admin', 'teacher', 'student', "
        "'platform_super_admin')",
    )

    # Remove the college registration table.
    op.drop_table("college_registrations")
