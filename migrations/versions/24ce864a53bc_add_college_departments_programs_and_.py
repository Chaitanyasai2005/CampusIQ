
"""Add college departments programs and student allocation

Revision ID: 24ce864a53bc
Revises: 43d604c2540f
Create Date: 2026-12-24 22:14:05.408557

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '24ce864a53bc'
down_revision = '43d604c2540f'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('college_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ['college_id'], ['colleges.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'college_id', 'code', name='uq_department_college_code'
        ),
        sa.UniqueConstraint(
            'college_id', 'name', name='uq_department_college_name'
        )
    )

    with op.batch_alter_table('departments', schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f('ix_departments_college_id'),
            ['college_id'],
            unique=False
        )

    op.create_table(
        'programs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('college_id', sa.Integer(), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('qualification', sa.String(length=80), nullable=True),
        sa.Column('total_semesters', sa.Integer(), nullable=False),
        sa.Column('duration_years', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            'total_semesters >= 1 AND total_semesters <= 12',
            name='ck_program_total_semesters'
        ),
        sa.ForeignKeyConstraint(
            ['college_id'], ['colleges.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['department_id'], ['departments.id'], ondelete='RESTRICT'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'college_id', 'code', name='uq_program_college_code'
        )
    )

    with op.batch_alter_table('programs', schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f('ix_programs_college_id'),
            ['college_id'],
            unique=False
        )
        batch_op.create_index(
            batch_op.f('ix_programs_department_id'),
            ['department_id'],
            unique=False
        )

    with op.batch_alter_table('students', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('department_id', sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column('program_id', sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column('admission_year', sa.String(length=9), nullable=True)
        )
        batch_op.add_column(
            sa.Column('current_semester', sa.Integer(), nullable=True)
        )

        batch_op.create_index(
            batch_op.f('ix_students_department_id'),
            ['department_id'],
            unique=False
        )
        batch_op.create_index(
            batch_op.f('ix_students_program_id'),
            ['program_id'],
            unique=False
        )

        batch_op.create_foreign_key(
            'fk_students_program_id_programs',
            'programs',
            ['program_id'],
            ['id'],
            ondelete='RESTRICT'
        )
        batch_op.create_foreign_key(
            'fk_students_department_id_departments',
            'departments',
            ['department_id'],
            ['id'],
            ondelete='RESTRICT'
        )


def downgrade():
    with op.batch_alter_table('students', schema=None) as batch_op:
        batch_op.drop_constraint(
            'fk_students_program_id_programs',
            type_='foreignkey'
        )
        batch_op.drop_constraint(
            'fk_students_department_id_departments',
            type_='foreignkey'
        )
        batch_op.drop_index(
            batch_op.f('ix_students_program_id')
        )
        batch_op.drop_index(
            batch_op.f('ix_students_department_id')
        )
        batch_op.drop_column('current_semester')
        batch_op.drop_column('admission_year')
        batch_op.drop_column('program_id')
        batch_op.drop_column('department_id')

    with op.batch_alter_table('programs', schema=None) as batch_op:
        batch_op.drop_index(
            batch_op.f('ix_programs_department_id')
        )
        batch_op.drop_index(
            batch_op.f('ix_programs_college_id')
        )

    op.drop_table('programs')

    with op.batch_alter_table('departments', schema=None) as batch_op:
        batch_op.drop_index(
            batch_op.f('ix_departments_college_id')
        )

    op.drop_table('departments')
