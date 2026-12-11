import csv
import io
from datetime import date, datetime

from sqlalchemy.orm import Session

from . import crud, models

MAX_LINHAS = 5000
COLUNAS_OBRIGATORIAS = {"data", "descricao", "valor"}


def _converter_data(texto: str) -> date:
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto.strip(), formato).date()
        except ValueError:
            continue
    raise ValueError("data inválida (use AAAA-MM-DD ou DD/MM/AAAA)")


def _converter_valor(texto: str) -> float:
    limpo = texto.strip().replace("R$", "").replace(" ", "")
    if "," in limpo:
        # formato brasileiro: 1.234,56
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        raise ValueError("valor inválido")


def importar_csv(db: Session, empresa_id: int, conteudo: str) -> dict:
    conteudo = conteudo.lstrip("\ufeff")
    primeira_linha = conteudo.splitlines()[0] if conteudo.strip() else ""
    delimitador = ";" if primeira_linha.count(";") > primeira_linha.count(",") else ","

    leitor = csv.DictReader(io.StringIO(conteudo), delimiter=delimitador)
    if not leitor.fieldnames:
        raise ValueError("Arquivo vazio.")

    leitor.fieldnames = [
        c.strip().lower().replace("descrição", "descricao") for c in leitor.fieldnames
    ]
    faltando = COLUNAS_OBRIGATORIAS - set(leitor.fieldnames)
    if faltando:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(sorted(faltando))}")

    categorias = {c.nome.lower(): c.id for c in crud.listar_categorias(db)}
    importadas = 0
    erros = []

    for numero, linha in enumerate(leitor, start=2):
        if numero - 1 > MAX_LINHAS:
            raise ValueError(f"O arquivo passa do limite de {MAX_LINHAS} linhas.")

        try:
            descricao = (linha.get("descricao") or "").strip()
            if not descricao:
                raise ValueError("descrição vazia")

            data_transacao = _converter_data(linha.get("data") or "")
            valor = _converter_valor(linha.get("valor") or "")

            tipo = (linha.get("tipo") or "").strip().lower()
            if tipo and tipo not in ("receita", "despesa"):
                raise ValueError("tipo deve ser receita ou despesa")
            if not tipo:
                tipo = "despesa" if valor < 0 else "receita"

            valor = abs(valor)
            if valor == 0:
                raise ValueError("valor zerado")

            nome_categoria = ((linha.get("categoria") or "").strip() or "Sem categoria")[:50]
            categoria_id = categorias.get(nome_categoria.lower())
            if categoria_id is None:
                categoria = models.Categoria(nome=nome_categoria)
                db.add(categoria)
                db.flush()
                categoria_id = categoria.id
                categorias[nome_categoria.lower()] = categoria_id
        except ValueError as erro:
            erros.append({"linha": numero, "motivo": str(erro)})
            continue

        db.add(
            models.Transacao(
                descricao=descricao[:200],
                valor=valor,
                data=data_transacao,
                tipo=tipo,
                categoria_id=categoria_id,
                empresa_id=empresa_id,
            )
        )
        importadas += 1

    db.commit()
    return {"importadas": importadas, "erros": erros}