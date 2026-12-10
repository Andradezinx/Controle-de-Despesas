from sqlalchemy import select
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


def listar_transacoes(db: Session) -> list[models.Transacao]:
    return list(db.scalars(select(models.Transacao).order_by(models.Transacao.data.desc())))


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