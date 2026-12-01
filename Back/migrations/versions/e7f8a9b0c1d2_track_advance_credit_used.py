"""Track supplier credit paid together with an advance."""

from alembic import op
import sqlalchemy as sa


revision = "e7f8a9b0c1d2"
down_revision = "d6e7f8a9b0c1"
branch_labels = None
depends_on = None


def upgrade() -> None:
	op.add_column("advances", sa.Column("credit_used", sa.Numeric(12, 2), server_default="0", nullable=False))
	op.create_check_constraint("ck_advances_credit_used_gte_zero", "advances", "credit_used >= 0")


def downgrade() -> None:
	op.drop_constraint("ck_advances_credit_used_gte_zero", "advances", type_="check")
	op.drop_column("advances", "credit_used")
