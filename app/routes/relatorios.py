from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/relatorios", tags=["Relatórios"])


@router.get("/evolucao", response_model=list[schemas.EvolucaoMes])
def evolucao(
    empresa_id: int, ano: int = Query(ge=2000, le=2100), db: Session = Depends(get_db)
):
    return crud.evolucao_anual(db, empresa_id, ano)