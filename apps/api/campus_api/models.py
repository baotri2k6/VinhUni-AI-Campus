from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Time,
    UniqueConstraint,
    Uuid,
    false,
    func,
)

metadata = MetaData()

accounts = Table(
    "accounts", metadata,
    Column("id", Uuid, primary_key=True),
    Column("email", String(320), nullable=False),
    Column("password_hash", String, nullable=False),
    Column("active", Boolean, nullable=False),
    Column("pending_activation", Boolean, nullable=False, server_default=false()),
    Column("student_id_display", String(64)),
    Column("role", String(8), nullable=False),
    Column("authorization_version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    Column("updated_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    CheckConstraint("role IN ('student', 'lecturer', 'admin')", name="account_role"),
)

identifiers = Table(
    "login_identifiers", metadata,
    Column("canonical_value", String(320), primary_key=True),
    Column("account_id", ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("kind", String(10), nullable=False),
    UniqueConstraint("account_id", "kind", name="one_identifier_per_kind"),
    CheckConstraint("kind IN ('email', 'student_id')", name="identifier_kind"),
)

summaries = Table(
    "student_summaries", metadata,
    Column("account_id", ForeignKey("accounts.id", ondelete="CASCADE"), primary_key=True),
    Column("gpa", Float),
    Column("earned_credits", Integer),
    Column("required_graduation_credits", Integer),
    Column("progress", Float),
    CheckConstraint("gpa BETWEEN 0 AND 4", name="gpa_range"),
    CheckConstraint("earned_credits >= 0", name="earned_credits_range"),
    CheckConstraint("required_graduation_credits > 0", name="required_credits_range"),
    CheckConstraint("progress BETWEEN 0 AND 100", name="progress_range"),
)

timetable = Table(
    "timetable_entries", metadata,
    Column("id", Uuid, primary_key=True),
    Column("account_id", ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("weekday", Integer, nullable=False),
    Column("start", Time, nullable=False),
    Column("end", Time, nullable=False),
    Column("course_label", String, nullable=False),
    Column("location", String, nullable=False),
    CheckConstraint("weekday BETWEEN 1 AND 7", name="weekday_range"),
    CheckConstraint('"end" > start', name="class_time_order"),
    Index("timetable_account_day", "account_id", "weekday"),
)


activation_tokens = Table(
    "activation_tokens", metadata,
    Column("digest", String(64), primary_key=True),
    Column("account_id", ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    Column("used_at", BigInteger),
    Column("revoked_at", BigInteger),
    Index("activation_account", "account_id"),
)

import_audits = Table(
    "student_import_audits", metadata,
    Column("id", Uuid, primary_key=True),
    Column("admin_id", ForeignKey("accounts.id"), nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
    Column("created", Integer, nullable=False),
    Column("existing", Integer, nullable=False),
    Column("rejected", Integer, nullable=False),
)


def canonical_identifier(value: str) -> str:
    return value.strip().casefold()
