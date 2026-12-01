"""Add an optional internal observation to purchases."""

from alembic import op
import sqlalchemy as sa


revision = "d6e7f8a9b0c1"
down_revision = "b5c6d7e8f9a0"
branch_labels = None
depends_on = None


def upgrade() -> None:
	op.add_column("purchases", sa.Column("observation", sa.Text(), nullable=True))


def downgrade() -> None:
	op.drop_column("purchases", "observation")
