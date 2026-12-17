"""Persist revocable auth sessions and scheduled reminders."""
import sqlalchemy as sa
from alembic import op

revision = "20261216_0002"
down_revision = "20261216_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "auth_sessions" not in inspector.get_table_names():
        op.create_table(
            "auth_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("token_id", sa.String(length=36), nullable=False, unique=True),
            sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_auth_sessions_token_id", "auth_sessions", ["token_id"], unique=True)
        op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    notification_cols = {c["name"] for c in inspector.get_columns("notifications")}
    if "deliver_at" not in notification_cols:
        op.add_column("notifications", sa.Column("deliver_at", sa.DateTime(timezone=True), nullable=True))
    clinic_cols = {c["name"] for c in inspector.get_columns("clinic_information")}
    if "reminder_lead_minutes" not in clinic_cols:
        op.add_column("clinic_information", sa.Column("reminder_lead_minutes", sa.Integer(), nullable=False, server_default="1440"))


def downgrade() -> None:
    op.drop_column("clinic_information", "reminder_lead_minutes")
    op.drop_column("notifications", "deliver_at")
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_token_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
