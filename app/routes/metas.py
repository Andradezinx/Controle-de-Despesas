from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/metas", tags=["Metas"])


@router.put("/", response_model=schemas.MetaOut)
def definir(dados: schemas.MetaCreate, db: Session = Depends(get_db)):
    """Cria a meta da categoria ou atualiza o valor se ela já existir."""
    if not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    if not crud.obter_categoria(db, dados.categoria_id):
        raise HTTPException(status_code=404, detail="Categoria não encontrada")
    return crud.salvar_meta(db, dados)


@router.get("/", response_model=list[schemas.MetaOut])
def listar(empresa_id: int, db: Session = Depends(get_db)):
    return crud.listar_metas(db, empresa_id)


@router.get("/status", response_model=list[schemas.StatusMeta])
def status(
    empresa_id: int,
    ano: int = Query(ge=2000, le=2100),
    mes: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
):
    return crud.status_metas(db, empresa_id, ano, mes)


@router.delete("/{meta_id}", status_code=204)
def excluir(meta_id: int, db: Session = Depends(get_db)):
    meta = crud.obter_meta(db, meta_id)
    if not meta:
        raise HTTPException(status_code=404, detail="Meta não encontrada")
    crud.excluir_meta(db, meta)