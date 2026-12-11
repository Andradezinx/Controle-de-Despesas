import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import models
from .database import Base, engine
from .routes import categorias, metas, relatorios, transacoes
from .seed import popular_dados_demo

Base.metadata.create_all(bind=engine)

# Só roda online, onde a variável DEMO_DATA=1 está configurada
if os.getenv("DEMO_DATA") == "1":
    popular_dados_demo()

app = FastAPI(title="Controle de Despesas")

app.include_router(categorias.router)
app.include_router(transacoes.router)
app.include_router(metas.router)
app.include_router(relatorios.router)

# O front-end continua sendo montado por último
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")