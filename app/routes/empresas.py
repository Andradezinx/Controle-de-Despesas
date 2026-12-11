from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/empresas", tags=["Empresas"])


@router.post("/", response_model=schemas.EmpresaOut, status_code=201)
def criar(dados: schemas.EmpresaCreate, db: Session = Depends(get_db)):
    if crud.obter_empresa_por_nome(db, dados.nome):
        raise HTTPException(status_code=400, detail="Empresa já existe")
    return crud.criar_empresa(db, dados)


@router.get("/", response_model=list[schemas.EmpresaOut])
def listar(db: Session = Depends(get_db)):
    return crud.listar_empresas(db)


@router.post("/{empresa_id}/contas", response_model=schemas.ContaOut, status_code=201)
def criar_conta(empresa_id: int, dados: schemas.ContaCreate, db: Session = Depends(get_db)):
    if not crud.obter_empresa(db, empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    if crud.obter_conta_por_nome(db, empresa_id, dados.nome):
        raise HTTPException(status_code=400, detail="Conta já existe nessa empresa")
    return crud.criar_conta(db, empresa_id, dados)


@router.get("/{empresa_id}/contas", response_model=list[schemas.ContaOut])
def listar_contas(empresa_id: int, db: Session = Depends(get_db)):
    if not crud.obter_empresa(db, empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    return crud.listar_contas(db, empresa_id)
