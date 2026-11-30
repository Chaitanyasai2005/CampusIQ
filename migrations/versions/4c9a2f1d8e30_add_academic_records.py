"""add academic marks and attendance records

Revision ID: 4c9a2f1d8e30
Revises: 7bd77995680e
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa

revision = "4c9a2f1d8e30"
down_revision = "7bd77995680e"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "academic_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("teacher_id", sa.Integer(), nullable=False),
        sa.Column("academic_year", sa.String(length=9), nullable=False),
        sa.Column("semester", sa.Integer(), nullable=False),
        sa.Column("mid1", sa.Integer(), nullable=True),
        sa.Column("mid2", sa.Integer(), nullable=True),
        sa.Column("assignment1", sa.Integer(), nullable=True),
        sa.Column("assignment2", sa.Integer(), nullable=True),
        sa.Column("classes_conducted", sa.Integer(), nullable=False),
        sa.Column("classes_attended", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("semester >= 1 AND semester <= 8", name="ck_academic_record_semester"),
        sa.CheckConstraint("mid1 IS NULL OR (mid1 >= 0 AND mid1 <= 30)", name="ck_academic_record_mid1"),
        sa.CheckConstraint("mid2 IS NULL OR (mid2 >= 0 AND mid2 <= 30)", name="ck_academic_record_mid2"),
        sa.CheckConstraint("assignment1 IS NULL OR (assignment1 >= 0 AND assignment1 <= 30)", name="ck_academic_record_assignment1"),
        sa.CheckConstraint("assignment2 IS NULL OR (assignment2 >= 0 AND assignment2 <= 30)", name="ck_academic_record_assignment2"),
        sa.CheckConstraint("classes_conducted >= 0", name="ck_academic_record_classes_conducted"),
        sa.CheckConstraint("classes_attended >= 0 AND classes_attended <= classes_conducted", name="ck_academic_record_classes_attended"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["teacher_id"], ["teachers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", "subject_id", "academic_year", "semester", name="uq_academic_record_student_subject_period"),
    )
    op.create_index("ix_academic_records_student_id", "academic_records", ["student_id"])
    op.create_index("ix_academic_records_subject_id", "academic_records", ["subject_id"])
    op.create_index("ix_academic_records_teacher_id", "academic_records", ["teacher_id"])


def downgrade():
    op.drop_index("ix_academic_records_teacher_id", table_name="academic_records")
    op.drop_index("ix_academic_records_subject_id", table_name="academic_records")
    op.drop_index("ix_academic_records_student_id", table_name="academic_records")
    op.drop_table("academic_records")
