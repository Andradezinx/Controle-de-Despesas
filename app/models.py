from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Empresa(Base):
    __tablename__ = "empresas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), unique=True)

    contas: Mapped[list["Conta"]] = relationship(back_populates="empresa")


class Conta(Base):
    """Conta de uma empresa: conta corrente de banco ou caixa em espécie."""

    __tablename__ = "contas"
    __table_args__ = (UniqueConstraint("empresa_id", "nome", name="uq_contas_empresa_nome"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    nome: Mapped[str] = mapped_column(String(80))
    tipo: Mapped[str] = mapped_column(String(10))  # "banco" ou "especie"

    empresa: Mapped["Empresa"] = relationship(back_populates="contas")


class Categoria(Base):
    __tablename__ = "categorias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(50), unique=True)
    # Código curto de classificação (ex.: "DESP PES") e linha da DRE onde entra.
    # O catálogo é global: as empresas compartilham as mesmas classificações.
    codigo: Mapped[str | None] = mapped_column(String(20), unique=True)
    grupo_dre: Mapped[str | None] = mapped_column(String(40))

    transacoes: Mapped[list["Transacao"]] = relationship(back_populates="categoria")


class Transacao(Base):
    __tablename__ = "transacoes"
    __table_args__ = (UniqueConstraint("conta_id", "fitid", name="uq_transacoes_conta_fitid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    descricao: Mapped[str] = mapped_column(String(200))
    valor: Mapped[float]
    data: Mapped[date]
    tipo: Mapped[str] = mapped_column(String(10))  # "receita" ou "despesa"
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"))
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    conta_id: Mapped[int | None] = mapped_column(ForeignKey("contas.id"))
    fornecedor: Mapped[str | None] = mapped_column(String(200))
    historico: Mapped[str | None] = mapped_column(String(100))
    # Código do lançamento no extrato do banco (FITID do OFX). Impede importar duas vezes.
    fitid: Mapped[str | None] = mapped_column(String(80))

    categoria: Mapped["Categoria"] = relationship(back_populates="transacoes")

class Meta(Base):
    __tablename__ = "metas"
    __table_args__ = (
        UniqueConstraint("empresa_id", "categoria_id", name="uq_metas_empresa_categoria"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresas.id"))
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categorias.id"))
    valor: Mapped[float]
