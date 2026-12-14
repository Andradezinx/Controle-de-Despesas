import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registra as tabelas para o Alembic)
from .routes import categorias, empresas, metas, ofx, relatorios, transacoes
from .seed import popular_dados_demo

# O esquema do banco é criado e atualizado pelo Alembic: `alembic upgrade head`.

# Só roda online, onde a variável DEMO_DATA=1 está configurada
if os.getenv("DEMO_DATA") == "1":
    popular_dados_demo()

app = FastAPI(title="Controle de Despesas")

app.include_router(empresas.router)
app.include_router(categorias.router)
app.include_router(transacoes.router)
app.include_router(metas.router)
app.include_router(ofx.router)
app.include_router(relatorios.router)

# O front-end continua sendo montado por último
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")