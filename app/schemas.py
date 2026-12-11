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