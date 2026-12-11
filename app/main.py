from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import models
from .database import Base, engine
from .routes import categorias, transacoes

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Controle de Despesas")

app.include_router(categorias.router)
app.include_router(transacoes.router)

# O front-end precisa ser montado por último, senão ele "engole" as rotas da API
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")