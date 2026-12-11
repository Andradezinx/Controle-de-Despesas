"""Empresa obrigatória em transações e metas (Etapa 7b).

- transações: empresa_id passa a ser obrigatório;
- metas: ganham empresa_id, e a unicidade passa a ser por (empresa, categoria),
  já que cada empresa tem as suas metas;
- dados antigos sem dono vão para a "Empresa padrão".

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def _empresa_padrao(conexao) -> int:
    consulta = sa.text("SELECT id FROM empresas WHERE nome = 'Empresa padrão'")
    id_ = conexao.execute(consulta).scalar()
    if id_ is None:
        conexao.execute(sa.text("INSERT INTO empresas (nome) VALUES ('Empresa padrão')"))
        id_ = conexao.execute(consulta).scalar()
    return id_


def upgrade() -> None:
    conexao = op.get_bind()

    # 1) Transações sem empresa ganham a empresa padrão; depois o campo vira obrigatório
    sem_dono = conexao.execute(
        sa.text("SELECT COUNT(*) FROM transacoes WHERE empresa_id IS NULL")
    ).scalar()
    if sem_dono:
        conexao.execute(
            sa.text("UPDATE transacoes SET empresa_id = :e WHERE empresa_id IS NULL"),
            {"e": _empresa_padrao(conexao)},
        )
    with op.batch_alter_table("transacoes") as batch:
        batch.alter_column("empresa_id", existing_type=sa.Integer(), nullable=False)

    # 2) Metas: a tabela é refeita (a unicidade antiga, só por categoria, não tinha nome)
    op.create_table(
        "metas_novas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("empresa_id", sa.Integer(), sa.ForeignKey("empresas.id"), nullable=False),
        sa.Column("categoria_id", sa.Integer(), sa.ForeignKey("categorias.id"), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.UniqueConstraint("empresa_id", "categoria_id", name="uq_metas_empresa_categoria"),
    )
    if conexao.execute(sa.text("SELECT COUNT(*) FROM metas")).scalar():
        conexao.execute(
            sa.text(
                "INSERT INTO metas_novas (id, empresa_id, categoria_id, valor) "
                "SELECT id, :e, categoria_id, valor FROM metas"
            ),
            {"e": _empresa_padrao(conexao)},
        )
    op.drop_table("metas")
    op.rename_table("metas_novas", "metas")


def downgrade() -> None:
    conexao = op.get_bind()

    op.create_table(
        "metas_antigas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "categoria_id", sa.Integer(), sa.ForeignKey("categorias.id"), nullable=False, unique=True
        ),
        sa.Column("valor", sa.Float(), nullable=False),
    )
    # Voltando a uma meta por categoria, fica a mais antiga de cada uma
    conexao.execute(
        sa.text(
            "INSERT INTO metas_antigas (id, categoria_id, valor) "
            "SELECT id, categoria_id, valor FROM metas "
            "WHERE id IN (SELECT MIN(id) FROM metas GROUP BY categoria_id)"
        )
    )
    op.drop_table("metas")
    op.rename_table("metas_antigas", "metas")

    with op.batch_alter_table("transacoes") as batch:
        batch.alter_column("empresa_id", existing_type=sa.Integer(), nullable=True)
