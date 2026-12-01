"""Create account and student summary tables."""

import sqlalchemy as sa
from alembic import op

revision = "0001_phase3_auth"
down_revision = None


def upgrade():
    op.create_table(
        "accounts",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String, nullable=False),
        sa.Column("active", sa.Boolean, nullable=False),
        sa.Column("role", sa.String(8), nullable=False),
        sa.Column("authorization_version", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("role IN ('student', 'lecturer', 'admin')", name="account_role"),
    )
    op.create_table(
        "login_identifiers",
        sa.Column("canonical_value", sa.String(320), primary_key=True),
        sa.Column("account_id", sa.Uuid, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.UniqueConstraint("account_id", "kind", name="one_identifier_per_kind"),
        sa.CheckConstraint("kind IN ('email', 'student_id')", name="identifier_kind"),
    )
    op.create_table(
        "student_summaries",
        sa.Column("account_id", sa.Uuid, sa.ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("gpa", sa.Float),
        sa.Column("earned_credits", sa.Integer),
        sa.Column("required_graduation_credits", sa.Integer),
        sa.Column("progress", sa.Float),
        sa.CheckConstraint("gpa BETWEEN 0 AND 4", name="gpa_range"),
        sa.CheckConstraint("earned_credits >= 0", name="earned_credits_range"),
        sa.CheckConstraint("required_graduation_credits > 0", name="required_credits_range"),
        sa.CheckConstraint("progress BETWEEN 0 AND 100", name="progress_range"),
    )
    op.create_table(
        "timetable_entries",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("account_id", sa.Uuid, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("weekday", sa.Integer, nullable=False),
        sa.Column("start", sa.Time, nullable=False),
        sa.Column("end", sa.Time, nullable=False),
        sa.Column("course_label", sa.String, nullable=False),
        sa.Column("location", sa.String, nullable=False),
        sa.CheckConstraint("weekday BETWEEN 1 AND 7", name="weekday_range"),
        sa.CheckConstraint('"end" > start', name="class_time_order"),
    )
    op.create_index("timetable_account_day", "timetable_entries", ["account_id", "weekday"])


def downgrade():
    for table in ("timetable_entries", "student_summaries", "login_identifiers", "accounts"):
        op.drop_table(table)
