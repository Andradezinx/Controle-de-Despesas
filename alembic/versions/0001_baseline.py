"""Esquema original (Etapas 1 a 6): categorias, transações e metas.

Bancos criados antes do Alembic já têm essas tabelas. Neles, não rode esta
migração: marque-a como aplicada com `alembic stamp 0001`.

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "categorias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(50), nullable=False, unique=True),
    )
    op.create_table(
        "transacoes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("descricao", sa.String(200), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("categoria_id", sa.Integer(), sa.ForeignKey("categorias.id"), nullable=False),
    )
    op.create_table(
        "metas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "categoria_id", sa.Integer(), sa.ForeignKey("categorias.id"), nullable=False, unique=True
        ),
        sa.Column("valor", sa.Float(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("metas")
    op.drop_table("transacoes")
    op.drop_table("categorias")
