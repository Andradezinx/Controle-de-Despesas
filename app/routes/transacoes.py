from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, importacao, schemas, sugestoes
from ..database import get_db

router = APIRouter(prefix="/transacoes", tags=["Transações"])


def _validar_empresa_e_conta(db: Session, dados: schemas.TransacaoCreate) -> None:
    if dados.empresa_id is not None and not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    if dados.conta_id is not None:
        conta = crud.obter_conta(db, dados.conta_id)
        if not conta:
            raise HTTPException(status_code=404, detail="Conta não encontrada")
        if conta.empresa_id != dados.empresa_id:
            raise HTTPException(status_code=400, detail="A conta não pertence a essa empresa")


@router.post("/", response_model=schemas.TransacaoOut, status_code=201)
def criar(dados: schemas.TransacaoCreate, db: Session = Depends(get_db)):
    if not crud.obter_categoria(db, dados.categoria_id):
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    _validar_empresa_e_conta(db, dados)
    return crud.criar_transacao(db, dados)


@router.post("/importar", response_model=schemas.ResultadoImportacao)
def importar(dados: schemas.ImportacaoCSV, db: Session = Depends(get_db)):
    if not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    try:
        return importacao.importar_csv(db, dados.empresa_id, dados.conteudo)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))


@router.get("/", response_model=list[schemas.TransacaoOut])
def listar(
    empresa_id: int,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria_id: int | None = None,
    tipo: Literal["receita", "despesa"] | None = None,
    db: Session = Depends(get_db),
):
    return crud.listar_transacoes(db, empresa_id, data_inicio, data_fim, categoria_id, tipo)


@router.get("/resumo", response_model=schemas.ResumoMensal)
def resumo(
    empresa_id: int,
    ano: int = Query(ge=2000, le=2100),
    mes: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
):
    return crud.resumo_mensal(db, empresa_id, ano, mes)


@router.get("/pendentes", response_model=list[schemas.TransacaoOut])
def pendentes(empresa_id: int, db: Session = Depends(get_db)):
    return crud.listar_pendentes(db, empresa_id)


def _calcular_sugestoes(db: Session, empresa_id: int) -> schemas.SugestoesOut:
    motor = sugestoes.Motor(crud.exemplos_classificados(db, empresa_id))
    itens: list[schemas.SugestaoOut] = []
    ambiguas = sem_sugestao = 0
    for t in crud.listar_pendentes(db, empresa_id):
        resultado = motor.sugerir(t.tipo, sugestoes.montar_texto(t.fornecedor, t.historico, t.descricao))
        if resultado is None:
            sem_sugestao += 1
        elif resultado.categoria_id is None:
            ambiguas += 1
        else:
            itens.append(
                schemas.SugestaoOut(
                    transacao_id=t.id,
                    categoria_id=resultado.categoria_id,
                    confianca=resultado.confianca,
                    motivo=resultado.motivo,
                )
            )
    return schemas.SugestoesOut(sugestoes=itens, ambiguas=ambiguas, sem_sugestao=sem_sugestao)


@router.get("/sugestoes", response_model=schemas.SugestoesOut)
def sugestoes_de_classificacao(empresa_id: int, db: Session = Depends(get_db)):
    return _calcular_sugestoes(db, empresa_id)


@router.post("/aplicar-sugestoes", response_model=schemas.ResultadoAplicarSugestoes)
def aplicar_sugestoes(dados: schemas.AplicarSugestoes, db: Session = Depends(get_db)):
    """Aplica só as sugestões de confiança alta. As demais ficam para revisão manual."""
    if not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    por_categoria: dict[int, list[int]] = {}
    for s in _calcular_sugestoes(db, dados.empresa_id).sugestoes:
        if s.confianca == "alta":
            por_categoria.setdefault(s.categoria_id, []).append(s.transacao_id)
    aplicadas = sum(
        crud.classificar_em_lote(db, dados.empresa_id, ids, categoria_id)
        for categoria_id, ids in por_categoria.items()
    )
    return schemas.ResultadoAplicarSugestoes(aplicadas=aplicadas)


@router.post("/classificar", response_model=schemas.ResultadoClassificacaoLote)
def classificar(dados: schemas.ClassificarLote, db: Session = Depends(get_db)):
    if not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    if not crud.obter_categoria(db, dados.categoria_id):
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    atualizadas = crud.classificar_em_lote(
        db, dados.empresa_id, dados.transacao_ids, dados.categoria_id
    )
    return schemas.ResultadoClassificacaoLote(atualizadas=atualizadas)


@router.get("/{transacao_id}", response_model=schemas.TransacaoOut)
def obter(transacao_id: int, db: Session = Depends(get_db)):
    transacao = crud.obter_transacao(db, transacao_id)
    if not transacao:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    return transacao


@router.put("/{transacao_id}", response_model=schemas.TransacaoOut)
def atualizar(transacao_id: int, dados: schemas.TransacaoCreate, db: Session = Depends(get_db)):
    transacao = crud.obter_transacao(db, transacao_id)
    if not transacao:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    if not crud.obter_categoria(db, dados.categoria_id):
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    _validar_empresa_e_conta(db, dados)
    return crud.atualizar_transacao(db, transacao, dados)


@router.delete("/{transacao_id}", status_code=204)
def excluir(transacao_id: int, db: Session = Depends(get_db)):
    transacao = crud.obter_transacao(db, transacao_id)
    if not transacao:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    crud.excluir_transacao(db, transacao)