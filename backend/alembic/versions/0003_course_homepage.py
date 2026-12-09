"""course homepage featured flag

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-01

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "courses",
        sa.Column("featured_on_home", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column(
        "courses",
        sa.Column("home_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_column("courses", "home_order")
    op.drop_column("courses", "featured_on_home")
