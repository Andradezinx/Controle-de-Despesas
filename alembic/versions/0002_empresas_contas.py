"""Empresas, contas e campos de classificação (Etapa 7a).

- cria empresas e contas;
- categorias ganham codigo e grupo_dre;
- transações ganham empresa_id, conta_id, fornecedor e historico;
- as transações que já existiam passam a pertencer a uma empresa "Empresa padrão",
  para nenhum dado ficar sem dono.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    empresas = op.create_table(
        "empresas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nome", sa.String(100), nullable=False, unique=True),
    )
    op.create_table(
        "contas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("empresas.id"), nullable=False),
        sa.Column("nome", sa.String(80), nullable=False),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.UniqueConstraint("empresa_id", "nome", name="uq_contas_empresa_nome"),
    )

    with op.batch_alter_table("categorias") as batch:
        batch.add_column(sa.Column("codigo", sa.String(20), nullable=True))
        batch.add_column(sa.Column("grupo_dre", sa.String(40), nullable=True))
        batch.create_unique_constraint("uq_categorias_codigo", ["codigo"])

    with op.batch_alter_table("transacoes") as batch:
        batch.add_column(sa.Column("empresa_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("conta_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("fornecedor", sa.String(200), nullable=True))
        batch.add_column(sa.Column("historico", sa.String(100), nullable=True))
        batch.create_foreign_key("fk_transacoes_empresa", "empresas", ["empresa_id"], ["id"])
        batch.create_foreign_key("fk_transacoes_conta", "contas", ["conta_id"], ["id"])

    # Dono para os dados que já existiam
    conexao = op.get_bind()
    if conexao.execute(sa.text("SELECT COUNT(*) FROM transacoes")).scalar():
        op.bulk_insert(empresas, [{"nome": "Empresa padrão"}])
        conexao.execute(
            sa.text(
                "UPDATE transacoes SET empresa_id = "
                "(SELECT id FROM empresas WHERE nome = 'Empresa padrão')"
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("transacoes") as batch:
        batch.drop_constraint("fk_transacoes_conta", type_="foreignkey")
        batch.drop_constraint("fk_transacoes_empresa", type_="foreignkey")
        batch.drop_column("historico")
        batch.drop_column("fornecedor")
        batch.drop_column("conta_id")
        batch.drop_column("empresa_id")
    with op.batch_alter_table("categorias") as batch:
        batch.drop_constraint("uq_categorias_codigo", type_="unique")
        batch.drop_column("grupo_dre")
        batch.drop_column("codigo")
    op.drop_table("contas")
    op.drop_table("empresas")
