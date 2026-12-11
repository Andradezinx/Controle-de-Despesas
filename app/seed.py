from datetime import date

from sqlalchemy import func, select

from . import models
from .database import SessionLocal


def popular_dados_demo() -> None:
    """Cadastra dados de exemplo, só se o banco estiver vazio."""
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(models.Categoria)):
            return

        empresa = models.Empresa(nome="Empresa Demo")
        db.add(empresa)
        db.flush()

        categorias = {}
        for nome in ["Salário", "Alimentação", "Transporte", "Moradia", "Lazer", "Saúde"]:
            categoria = models.Categoria(nome=nome)
            db.add(categoria)
            db.flush()
            categorias[nome] = categoria.id

        hoje = date.today()
        for mes in range(1, hoje.month + 1):
            lancamentos = [
                ("Salário", "Salário", 4500.00, "receita", 5),
                ("Aluguel", "Moradia", 1200.00, "despesa", 10),
                ("Supermercado", "Alimentação", 600 + (mes * 37) % 90, "despesa", 12),
                ("Combustível", "Transporte", 250 + (mes * 53) % 70, "despesa", 15),
                ("Cinema e passeios", "Lazer", 150 + (mes * 29) % 100, "despesa", 20),
                ("Farmácia", "Saúde", 120.00, "despesa", 22),
            ]
            for descricao, categoria, valor, tipo, dia in lancamentos:
                db.add(
                    models.Transacao(
                        descricao=descricao,
                        valor=float(valor),
                        data=date(hoje.year, mes, dia),
                        tipo=tipo,
                        categoria_id=categorias[categoria],
                        empresa_id=empresa.id,
                    )
                )

        for categoria, limite in [("Alimentação", 700), ("Transporte", 400), ("Lazer", 150)]:
            db.add(
                models.Meta(
                    empresa_id=empresa.id,
                    categoria_id=categorias[categoria],
                    valor=float(limite),
                )
            )

        db.commit()