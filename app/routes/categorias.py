from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import classificacoes, crud, schemas
from ..database import get_db

router = APIRouter(prefix="/categorias", tags=["Categorias"])


@router.post("/", response_model=schemas.CategoriaOut, status_code=201)
def criar(dados: schemas.CategoriaCreate, db: Session = Depends(get_db)):
    if crud.obter_categoria_por_nome(db, dados.nome):
        raise HTTPException(status_code=400, detail="Categoria já existe")
    if dados.codigo and crud.obter_categoria_por_codigo(db, dados.codigo):
        raise HTTPException(status_code=400, detail="Já existe categoria com esse código")
    return crud.criar_categoria(db, dados)


@router.post("/importar", response_model=schemas.ResultadoClassificacoes)
def importar(dados: schemas.ClassificacoesCSV, db: Session = Depends(get_db)):
    """Carrega o catálogo de classificações (colunas: codigo, nome, grupo_dre)."""
    try:
        return classificacoes.carregar_csv(db, dados.conteudo)
    except classificacoes.CsvInvalido as erro:
        raise HTTPException(status_code=400, detail=str(erro))


@router.get("/", response_model=list[schemas.CategoriaOut])
def listar(db: Session = Depends(get_db)):
    return crud.listar_categorias(db)