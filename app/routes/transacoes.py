from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/transacoes", tags=["Transações"])


@router.post("/", response_model=schemas.TransacaoOut, status_code=201)
def criar(dados: schemas.TransacaoCreate, db: Session = Depends(get_db)):
    if not crud.obter_categoria(db, dados.categoria_id):
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    return crud.criar_transacao(db, dados)


@router.get("/", response_model=list[schemas.TransacaoOut])
def listar(db: Session = Depends(get_db)):
    return crud.listar_transacoes(db)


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
    return crud.atualizar_transacao(db, transacao, dados)


@router.delete("/{transacao_id}", status_code=204)
def excluir(transacao_id: int, db: Session = Depends(get_db)):
    transacao = crud.obter_transacao(db, transacao_id)
    if not transacao:
        raise HTTPException(status_code=404, detail="Transação não encontrada")
    crud.excluir_transacao(db, transacao)