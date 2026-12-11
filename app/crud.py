from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas


# ---------- Categorias ----------
def criar_categoria(db: Session, dados: schemas.CategoriaCreate) -> models.Categoria:
    categoria = models.Categoria(**dados.model_dump())
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


def listar_categorias(db: Session) -> list[models.Categoria]:
    return list(db.scalars(select(models.Categoria).order_by(models.Categoria.nome)))


def obter_categoria(db: Session, categoria_id: int) -> models.Categoria | None:
    return db.get(models.Categoria, categoria_id)


def obter_categoria_por_nome(db: Session, nome: str) -> models.Categoria | None:
    return db.scalar(select(models.Categoria).where(models.Categoria.nome == nome))


# ---------- Transações ----------
def criar_transacao(db: Session, dados: schemas.TransacaoCreate) -> models.Transacao:
    transacao = models.Transacao(**dados.model_dump())
    db.add(transacao)
    db.commit()
    db.refresh(transacao)
    return transacao


def listar_transacoes(
    db: Session,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria_id: int | None = None,
    tipo: str | None = None,
) -> list[models.Transacao]:
    consulta = select(models.Transacao)
    if data_inicio:
        consulta = consulta.where(models.Transacao.data >= data_inicio)
    if data_fim:
        consulta = consulta.where(models.Transacao.data <= data_fim)
    if categoria_id:
        consulta = consulta.where(models.Transacao.categoria_id == categoria_id)
    if tipo:
        consulta = consulta.where(models.Transacao.tipo == tipo)
    return list(db.scalars(consulta.order_by(models.Transacao.data.desc())))


def obter_transacao(db: Session, transacao_id: int) -> models.Transacao | None:
    return db.get(models.Transacao, transacao_id)


def atualizar_transacao(
    db: Session, transacao: models.Transacao, dados: schemas.TransacaoCreate
) -> models.Transacao:
    for campo, valor in dados.model_dump().items():
        setattr(transacao, campo, valor)
    db.commit()
    db.refresh(transacao)
    return transacao


def excluir_transacao(db: Session, transacao: models.Transacao) -> None:
    db.delete(transacao)
    db.commit()

def resumo_mensal(db: Session, ano: int, mes: int) -> dict:
    inicio = date(ano, mes, 1)
    fim = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)

    totais = db.execute(
        select(models.Transacao.tipo, func.sum(models.Transacao.valor))
        .where(models.Transacao.data >= inicio, models.Transacao.data < fim)
        .group_by(models.Transacao.tipo)
    ).all()
    por_tipo = {tipo: total for tipo, total in totais}
    receitas = por_tipo.get("receita", 0.0)
    despesas = por_tipo.get("despesa", 0.0)

    por_categoria = db.execute(
        select(models.Categoria.nome, func.sum(models.Transacao.valor))
        .join(models.Transacao)
        .where(
            models.Transacao.tipo == "despesa",
            models.Transacao.data >= inicio,
            models.Transacao.data < fim,
        )
        .group_by(models.Categoria.nome)
    ).all()

    return {
        "ano": ano,
        "mes": mes,
        "total_receitas": receitas,
        "total_despesas": despesas,
        "saldo": receitas - despesas,
        "despesas_por_categoria": [
            {"categoria": nome, "total": total} for nome, total in por_categoria
        ],
    }