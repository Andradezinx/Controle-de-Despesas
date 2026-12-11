from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CategoriaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=50)

class CategoriaOut(CategoriaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class TransacaoCreate(BaseModel):
    descricao: str = Field(min_length=1, max_length=200)
    valor: float = Field(gt=0)
    data: date
    tipo: Literal["receita", "despesa"]
    categoria_id: int

class TransacaoOut(TransacaoCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class GastoCategoria(BaseModel):
    categoria: str
    total: float

class ResumoMensal(BaseModel):
    ano: int
    mes: int
    total_receitas: float
    total_despesas: float
    saldo: float
    despesas_por_categoria: list[GastoCategoria]

class MetaCreate(BaseModel):
    categoria_id: int
    valor: float = Field(gt=0)


class MetaOut(MetaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class StatusMeta(BaseModel):
    meta_id: int
    categoria_id: int
    categoria: str
    meta: float
    gasto: float
    percentual: float
    estourou: bool


class EvolucaoMes(BaseModel):
    ano: int
    mes: int
    receitas: float
    despesas: float

class ImportacaoCSV(BaseModel):
    conteudo: str = Field(min_length=1, max_length=2_000_000)


class ErroImportacao(BaseModel):
    linha: int
    motivo: str


class ResultadoImportacao(BaseModel):
    importadas: int
    erros: list[ErroImportacao]