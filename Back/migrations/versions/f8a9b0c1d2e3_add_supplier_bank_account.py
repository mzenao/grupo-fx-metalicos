"""Allow supplier payments by bank account."""

from alembic import op
import sqlalchemy as sa


revision = "f8a9b0c1d2e3"
down_revision = "e7f8a9b0c1d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
	op.add_column("suppliers", sa.Column("bank_account", sa.JSON(), nullable=True))
	op.alter_column("suppliers", "pix_key_type", existing_type=sa.String(10), nullable=True)
	op.alter_column("suppliers", "pix_key_value", existing_type=sa.String(150), nullable=True)
	op.create_check_constraint(
		"ck_suppliers_payment_method",
		"suppliers",
		"(bank_account IS NULL AND pix_key_type IS NOT NULL AND pix_key_value IS NOT NULL) OR "
		"(bank_account IS NOT NULL AND pix_key_type IS NULL AND pix_key_value IS NULL)",
	)


def downgrade() -> None:
	if op.get_bind().execute(sa.text(
		"SELECT EXISTS (SELECT 1 FROM suppliers WHERE bank_account IS NOT NULL)"
	)).scalar_one():
		raise RuntimeError("Cadastre uma chave Pix para os fornecedores com conta bancária antes de reverter a migração")

	op.drop_constraint("ck_suppliers_payment_method", "suppliers", type_="check")
	op.alter_column("suppliers", "pix_key_value", existing_type=sa.String(150), nullable=False)
	op.alter_column("suppliers", "pix_key_type", existing_type=sa.String(10), nullable=False)
	op.drop_column("suppliers", "bank_account")
