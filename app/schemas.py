from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EmpresaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=100)


class EmpresaOut(EmpresaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ContaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=80)
    tipo: Literal["banco", "especie"]


class ContaOut(ContaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    empresa_id: int


class CategoriaCreate(BaseModel):
    nome: str = Field(min_length=1, max_length=50)
    codigo: str | None = Field(default=None, min_length=1, max_length=20)
    grupo_dre: str | None = Field(default=None, min_length=1, max_length=40)

class CategoriaOut(CategoriaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class TransacaoCreate(BaseModel):
    descricao: str = Field(min_length=1, max_length=200)
    valor: float = Field(gt=0)
    data: date
    tipo: Literal["receita", "despesa"]
    categoria_id: int
    empresa_id: int
    conta_id: int | None = None
    fornecedor: str | None = Field(default=None, max_length=200)
    historico: str | None = Field(default=None, max_length=100)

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
    empresa_id: int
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
    empresa_id: int
    conteudo: str = Field(min_length=1, max_length=2_000_000)


class ErroImportacao(BaseModel):
    linha: int
    motivo: str


class ResultadoImportacao(BaseModel):
    importadas: int
    erros: list[ErroImportacao]


class OfxEntrada(BaseModel):
    empresa_id: int
    conta_id: int
    conteudo: str


class OfxLancamentoOut(BaseModel):
    fitid: str
    data: date
    valor: float
    tipo: Literal["receita", "despesa"]
    descricao: str
    historico: str | None
    duplicado: bool


class OfxPreviaOut(BaseModel):
    banco_id: str | None
    conta_no_arquivo: str | None
    periodo_inicio: date | None
    periodo_fim: date | None
    saldo_final: float | None
    data_saldo: date | None
    total_creditos: float
    total_debitos: float
    novos: int
    duplicados: int
    avisos: list[str]
    lancamentos: list[OfxLancamentoOut]


class OfxImportacaoOut(BaseModel):
    importadas: int
    duplicadas: int
    avisos: list[str]


class ClassificacoesCSV(BaseModel):
    conteudo: str = Field(min_length=1, max_length=2_000_000)


class ResultadoClassificacoes(BaseModel):
    criadas: int
    atualizadas: int
    erros: list[ErroImportacao]


class ClassificarLote(BaseModel):
    empresa_id: int
    categoria_id: int
    transacao_ids: list[int] = Field(min_length=1, max_length=5000)


class ResultadoClassificacaoLote(BaseModel):
    atualizadas: int


class SugestaoOut(BaseModel):
    transacao_id: int
    categoria_id: int
    confianca: Literal["alta", "media", "baixa"]
    motivo: str


class SugestoesOut(BaseModel):
    sugestoes: list[SugestaoOut]
    ambiguas: int  # histórico contraditório: o sistema prefere não sugerir
    sem_sugestao: int


class AplicarSugestoes(BaseModel):
    empresa_id: int


class ResultadoAplicarSugestoes(BaseModel):
    aplicadas: int
