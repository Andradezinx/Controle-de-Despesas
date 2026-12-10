from fastapi import FastAPI

from . import models
from .database import Base, engine
from .routes import categorias, transacoes

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Controle de Despesas")

app.include_router(categorias.router)
app.include_router(transacoes.router)


@app.get("/")
def raiz():
    return {"mensagem": "API funcionando"}