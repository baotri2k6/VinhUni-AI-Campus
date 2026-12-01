"""Add student import audits and account activation."""

import sqlalchemy as sa
from alembic import op

revision = "0002_demo_import"
down_revision = "0001_phase3_auth"


def upgrade():
    op.add_column("accounts", sa.Column(
        "pending_activation", sa.Boolean, nullable=False, server_default=sa.false(),
    ))
    op.add_column("accounts", sa.Column("student_id_display", sa.String(64)))
    op.create_table(
        "activation_tokens",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("account_id", sa.Uuid, sa.ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.BigInteger, nullable=False),
        sa.Column("used_at", sa.BigInteger),
        sa.Column("revoked_at", sa.BigInteger),
    )
    op.create_index("activation_account", "activation_tokens", ["account_id"])
    op.create_table(
        "student_import_audits",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("admin_id", sa.Uuid, sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created", sa.Integer, nullable=False),
        sa.Column("existing", sa.Integer, nullable=False),
        sa.Column("rejected", sa.Integer, nullable=False),
    )


def downgrade():
    op.drop_table("student_import_audits")
    op.drop_table("activation_tokens")
    op.drop_column("accounts", "student_id_display")
    op.drop_column("accounts", "pending_activation")
