"""Código do lançamento no extrato do banco (Etapa 8a).

A coluna fitid guarda o código que o banco dá a cada lançamento no OFX. Com a
unicidade por (conta, fitid), importar o mesmo extrato duas vezes não duplica nada.

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("transacoes") as batch:
        batch.add_column(sa.Column("fitid", sa.String(80), nullable=True))
        batch.create_unique_constraint("uq_transacoes_conta_fitid", ["conta_id", "fitid"])


def downgrade() -> None:
    with op.batch_alter_table("transacoes") as batch:
        batch.drop_constraint("uq_transacoes_conta_fitid", type_="unique")
        batch.drop_column("fitid")
