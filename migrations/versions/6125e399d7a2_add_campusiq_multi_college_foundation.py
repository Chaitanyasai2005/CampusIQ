
"""Add CampusIQ multi-college foundation with legacy data backfill."""

from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = "6125e399d7a2"
down_revision = "4c9a2f1d8e30"
branch_labels = None
depends_on = None


LEGACY_COLLEGE_NAME = "Annamacharya University"
LEGACY_COLLEGE_SLUG = "annamacharya-university"


def upgrade():
    # 1. Create colleges table.
    op.create_table(
        "colleges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("institution_type", sa.String(80), nullable=True),
        sa.Column("affiliation", sa.String(180), nullable=True),
        sa.Column("email", sa.String(120), nullable=True),
        sa.Column("phone", sa.String(30), nullable=True),
        sa.Column("address", sa.String(255), nullable=True),
        sa.Column("website", sa.String(255), nullable=True),
        sa.Column("logo_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'suspended')",
            name="ck_colleges_status",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"],
            ["users.id"],
            name="fk_colleges_reviewed_by_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_colleges_slug"),
    )

    # 2. Create college memberships.
    op.create_table(
        "college_memberships",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("college_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "role IN ('college_admin', 'hod', 'teacher', 'student')",
            name="ck_college_membership_role",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'invited', 'suspended')",
            name="ck_college_membership_status",
        ),
        sa.ForeignKeyConstraint(
            ["college_id"],
            ["colleges.id"],
            name="fk_college_memberships_college_id_colleges",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_college_memberships_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "college_id",
            name="uq_college_membership_user_college",
        ),
    )

    op.create_index(
        "ix_college_memberships_college_id",
        "college_memberships",
        ["college_id"],
    )
    op.create_index(
        "ix_college_memberships_user_id",
        "college_memberships",
        ["user_id"],
    )

    # 3. Create college settings.
    op.create_table(
        "college_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("college_id", sa.Integer(), nullable=False),
        sa.Column("setting_key", sa.String(100), nullable=False),
        sa.Column("setting_value", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["college_id"],
            ["colleges.id"],
            name="fk_college_settings_college_id_colleges",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "college_id",
            "setting_key",
            name="uq_college_setting_key",
        ),
    )

    op.create_index(
        "ix_college_settings_college_id",
        "college_settings",
        ["college_id"],
    )

    # 4. Create the approved legacy college.
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    bind = op.get_bind()

    colleges = sa.table(
        "colleges",
        sa.column("id", sa.Integer()),
        sa.column("name", sa.String(180)),
        sa.column("slug", sa.String(100)),
        sa.column("status", sa.String(20)),
        sa.column("created_at", sa.DateTime()),
        sa.column("updated_at", sa.DateTime()),
    )

    bind.execute(
        colleges.insert().values(
            name=LEGACY_COLLEGE_NAME,
            slug=LEGACY_COLLEGE_SLUG,
            status="approved",
            created_at=now,
            updated_at=now,
        )
    )

    legacy_college_id = bind.execute(
        sa.select(colleges.c.id).where(
            colleges.c.slug == LEGACY_COLLEGE_SLUG
        )
    ).scalar_one()

    # 5. Add nullable college_id columns.
    with op.batch_alter_table("students") as batch_op:
        batch_op.add_column(
            sa.Column("college_id", sa.Integer(), nullable=True)
        )

    with op.batch_alter_table("teachers") as batch_op:
        batch_op.add_column(
            sa.Column("college_id", sa.Integer(), nullable=True)
        )

    with op.batch_alter_table("subjects") as batch_op:
        batch_op.add_column(
            sa.Column("college_id", sa.Integer(), nullable=True)
        )

    # 6. Backfill existing records.
    for table_name in ("students", "teachers", "subjects"):
        bind.execute(
            sa.text(
                f"UPDATE `{table_name}` "
                "SET college_id = :college_id "
                "WHERE college_id IS NULL"
            ),
            {"college_id": legacy_college_id},
        )

    # 7. Add student college index and foreign key.
    with op.batch_alter_table("students") as batch_op:
        batch_op.create_index(
            "ix_students_college_id",
            ["college_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_students_college_id_colleges",
            "colleges",
            ["college_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    # 8. Add teacher college index and foreign key.
    with op.batch_alter_table("teachers") as batch_op:
        batch_op.create_index(
            "ix_teachers_college_id",
            ["college_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            "fk_teachers_college_id_colleges",
            "colleges",
            ["college_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    # 9. Change subject uniqueness to college-specific uniqueness.
    with op.batch_alter_table("subjects") as batch_op:
        batch_op.drop_constraint("code", type_="unique")
        batch_op.drop_constraint("name", type_="unique")

        batch_op.create_index(
            "ix_subjects_college_id",
            ["college_id"],
            unique=False,
        )

        batch_op.create_unique_constraint(
            "uq_subject_college_code",
            ["college_id", "code"],
        )
        batch_op.create_unique_constraint(
            "uq_subject_college_name",
            ["college_id", "name"],
        )

        batch_op.create_foreign_key(
            "fk_subjects_college_id_colleges",
            "colleges",
            ["college_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade():
    bind = op.get_bind()

    # Block downgrade if additional college data exists.
    other_colleges = bind.execute(
        sa.text(
            "SELECT COUNT(*) FROM colleges WHERE slug != :slug"
        ),
        {"slug": LEGACY_COLLEGE_SLUG},
    ).scalar_one()

    memberships = bind.execute(
        sa.text("SELECT COUNT(*) FROM college_memberships")
    ).scalar_one()

    settings = bind.execute(
        sa.text("SELECT COUNT(*) FROM college_settings")
    ).scalar_one()

    if other_colleges or memberships or settings:
        raise RuntimeError(
            "Downgrade blocked: additional colleges, memberships, or "
            "settings exist. Preserve this data before downgrade."
        )

    # Check whether old global subject uniqueness can be restored.
    duplicate_codes = bind.execute(
        sa.text(
            "SELECT COUNT(*) FROM ("
            "SELECT code FROM subjects "
            "GROUP BY code HAVING COUNT(*) > 1"
            ") AS duplicates"
        )
    ).scalar_one()

    duplicate_names = bind.execute(
        sa.text(
            "SELECT COUNT(*) FROM ("
            "SELECT name FROM subjects "
            "GROUP BY name HAVING COUNT(*) > 1"
            ") AS duplicates"
        )
    ).scalar_one()

    if duplicate_codes or duplicate_names:
        raise RuntimeError(
            "Downgrade blocked: subject codes or names are no longer "
            "globally unique."
        )

    # Remove teacher college relationship.
    with op.batch_alter_table("teachers") as batch_op:
        batch_op.drop_constraint(
            "fk_teachers_college_id_colleges",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_teachers_college_id")
        batch_op.drop_column("college_id")

    # Restore original subject schema.
    with op.batch_alter_table("subjects") as batch_op:
        batch_op.drop_constraint(
            "fk_subjects_college_id_colleges",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "uq_subject_college_name",
            type_="unique",
        )
        batch_op.drop_constraint(
            "uq_subject_college_code",
            type_="unique",
        )
        batch_op.drop_index("ix_subjects_college_id")
        batch_op.drop_column("college_id")
        batch_op.create_unique_constraint("name", ["name"])
        batch_op.create_unique_constraint("code", ["code"])

    # Remove student college relationship.
    with op.batch_alter_table("students") as batch_op:
        batch_op.drop_constraint(
            "fk_students_college_id_colleges",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_students_college_id")
        batch_op.drop_column("college_id")

    # Drop newly created tables.
    op.drop_index(
        "ix_college_settings_college_id",
        table_name="college_settings",
    )
    op.drop_table("college_settings")

    op.drop_index(
        "ix_college_memberships_user_id",
        table_name="college_memberships",
    )
    op.drop_index(
        "ix_college_memberships_college_id",
        table_name="college_memberships",
    )
    op.drop_table("college_memberships")

    op.drop_table("colleges")
