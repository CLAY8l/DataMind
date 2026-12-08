"""Create user accounts, refresh sessions, and password reset tokens."""

from alembic import op
import sqlalchemy as sa

revision = "0001_create_auth_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    for table_name in ("refresh_sessions", "password_reset_tokens"):
        token_column = "token_hash"
        timestamp_column = "revoked_at" if table_name == "refresh_sessions" else "used_at"
        op.create_table(
            table_name,
            sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
            sa.Column(
                "user_id",
                sa.Uuid(as_uuid=False),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(token_column, sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column(timestamp_column, sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            f"ix_{table_name}_user_id", table_name, ["user_id"], unique=False
        )
        op.create_index(
            f"ix_{table_name}_{token_column}",
            table_name,
            [token_column],
            unique=True,
        )


def downgrade() -> None:
    op.drop_table("password_reset_tokens")
    op.drop_table("refresh_sessions")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
