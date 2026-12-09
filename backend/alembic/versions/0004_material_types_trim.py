"""trim material types to text/document/test

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-03

"""

from typing import Sequence, Union

from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE materials
        SET type = 'document'
        WHERE type::text IN ('video', 'presentation')
        """
    )
    op.execute("ALTER TYPE material_type RENAME TO material_type_old")
    op.execute("CREATE TYPE material_type AS ENUM ('text', 'document', 'test')")
    op.execute(
        """
        ALTER TABLE materials
        ALTER COLUMN type TYPE material_type
        USING type::text::material_type
        """
    )
    op.execute("DROP TYPE material_type_old")


def downgrade() -> None:
    op.execute("ALTER TYPE material_type RENAME TO material_type_new")
    op.execute(
        "CREATE TYPE material_type AS ENUM ('text', 'video', 'presentation', 'document', 'test')"
    )
    op.execute(
        """
        ALTER TABLE materials
        ALTER COLUMN type TYPE material_type
        USING type::text::material_type
        """
    )
    op.execute("DROP TYPE material_type_new")
