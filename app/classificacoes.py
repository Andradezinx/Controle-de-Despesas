"""Carga do catálogo de classificações (código curto + nome + grupo da DRE) a partir de um CSV."""
import csv
import io

from sqlalchemy.orm import Session

from . import crud

LIMITES = {"codigo": 20, "nome": 50, "grupo_dre": 40}


class CsvInvalido(ValueError):
    """O CSV não tem as colunas necessárias."""


def carregar_csv(db: Session, texto: str) -> dict:
    """Cria ou atualiza classificações. Rodar de novo o mesmo CSV não duplica nada.

    Colunas: codigo, nome e, opcionalmente, grupo_dre. Aceita vírgula ou ponto e vírgula.
    """
    texto = texto.lstrip("\ufeff")
    primeira_linha = texto.splitlines()[0] if texto.strip() else ""
    separador = ";" if primeira_linha.count(";") > primeira_linha.count(",") else ","

    leitor = csv.DictReader(io.StringIO(texto), delimiter=separador)
    colunas = {(c or "").strip().lower() for c in (leitor.fieldnames or [])}
    if not {"codigo", "nome"} <= colunas:
        raise CsvInvalido("O CSV precisa das colunas codigo e nome (e, se quiser, grupo_dre).")

    criadas = atualizadas = 0
    erros: list[dict] = []

    for linha in leitor:
        numero = leitor.line_num  # linha do arquivo, mesmo com linhas em branco no meio
        dados = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()}
        codigo, nome, grupo = dados.get("codigo", ""), dados.get("nome", ""), dados.get("grupo_dre", "")
        if not codigo and not nome:
            continue  # linha em branco

        motivo = _validar(codigo, nome, grupo)
        if motivo is None:
            por_codigo = crud.obter_categoria_por_codigo(db, codigo)
            por_nome = crud.obter_categoria_por_nome(db, nome)
            alvo = por_codigo or por_nome
            if por_codigo and por_nome and por_codigo.id != por_nome.id:
                motivo = f'O nome "{nome}" já pertence a outra classificação.'
            elif alvo is not None and alvo.codigo not in (None, codigo):
                motivo = f'O nome "{nome}" já está ligado ao código {alvo.codigo}.'
        if motivo:
            erros.append({"linha": numero, "motivo": motivo})
            continue

        if alvo is None:
            alvo = crud.criar_categoria_com_codigo(db, nome, codigo, grupo or None)
            criadas += 1
        else:
            alvo.codigo, alvo.nome = codigo, nome
            if grupo:
                alvo.grupo_dre = grupo
            atualizadas += 1
        db.flush()  # a sessão não faz flush sozinha: sem isso, linhas repetidas não se enxergam

    db.commit()
    return {"criadas": criadas, "atualizadas": atualizadas, "erros": erros}


def _validar(codigo: str, nome: str, grupo: str) -> str | None:
    if not codigo:
        return "Falta o código."
    if not nome:
        return "Falta o nome."
    for campo, valor in (("codigo", codigo), ("nome", nome), ("grupo_dre", grupo)):
        if len(valor) > LIMITES[campo]:
            return f"{campo} passa de {LIMITES[campo]} caracteres."
    return None


if __name__ == "__main__":
    # Uso: python -m app.classificacoes docs/classificacoes.csv
    import sys
    from pathlib import Path

    from .database import SessionLocal

    if len(sys.argv) != 2:
        sys.exit("Uso: python -m app.classificacoes caminho/do/arquivo.csv")
    with SessionLocal() as sessao:
        resultado = carregar_csv(sessao, Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    print(f"{resultado['criadas']} criada(s), {resultado['atualizadas']} atualizada(s).")
    for erro in resultado["erros"]:
        print(f"  linha {erro['linha']}: {erro['motivo']}")
