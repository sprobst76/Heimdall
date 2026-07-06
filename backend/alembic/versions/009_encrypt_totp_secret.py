"""Widen users.totp_secret to Text and encrypt existing plaintext values.

CRITICAL finding S2: totp_secret was stored in cleartext. This migration
widens the column (the AES-GCM payload is longer than the raw base32 secret)
and encrypts any existing plaintext value in place. Safe to run multiple
times — values already carrying the "v1$" version tag are left untouched.

Revision ID: 009
Revises: 008
Create Date: 2026-07-06
"""

from alembic import op
import sqlalchemy as sa

from app.core.crypto import encrypt_secret, is_encrypted

revision = "009"
down_revision = "008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "totp_secret",
        existing_type=sa.String(64),
        type_=sa.Text(),
        existing_nullable=True,
    )

    conn = op.get_bind()
    users = sa.table(
        "users",
        sa.column("id", sa.Uuid()),
        sa.column("totp_secret", sa.Text()),
    )

    rows = conn.execute(
        sa.select(users.c.id, users.c.totp_secret).where(
            users.c.totp_secret.is_not(None)
        )
    ).fetchall()

    for row in rows:
        if is_encrypted(row.totp_secret):
            continue
        conn.execute(
            users.update()
            .where(users.c.id == row.id)
            .values(totp_secret=encrypt_secret(row.totp_secret))
        )


def downgrade() -> None:
    # Cleartext downgrade is intentionally not supported — decrypting back to
    # plaintext on downgrade would reintroduce the vulnerability this
    # migration fixes. Restore from a pre-migration backup if needed.
    op.alter_column(
        "users",
        "totp_secret",
        existing_type=sa.Text(),
        type_=sa.String(64),
        existing_nullable=True,
    )
