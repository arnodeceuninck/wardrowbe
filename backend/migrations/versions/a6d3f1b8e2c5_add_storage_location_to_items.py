"""add storage_location to clothing_items

Revision ID: a6d3f1b8e2c5
Revises: b5e2f8a4c1d7
Create Date: 2026-12-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a6d3f1b8e2c5"
down_revision: str | None = "b5e2f8a4c1d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("clothing_items", sa.Column("storage_location", sa.String(100), nullable=True))


def downgrade() -> None:
    op.drop_column("clothing_items", "storage_location")
