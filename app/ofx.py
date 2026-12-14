"""Leitura de extratos bancários no formato OFX (versão 1.x, SGML, e 2.x, XML).

O módulo não depende de nada do restante do projeto: recebe o texto do arquivo
e devolve o extrato já em estruturas simples.
"""
import hashlib
import html
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation


class OfxInvalido(ValueError):
    """O arquivo não é um OFX legível."""


@dataclass
class LancamentoOfx:
    fitid: str
    data: date
    valor: Decimal  # com sinal: negativo é saída, positivo é entrada
    descricao: str
    historico: str | None = None


@dataclass
class ExtratoOfx:
    banco_id: str | None = None
    conta_id: str | None = None
    inicio: date | None = None
    fim: date | None = None
    saldo_final: Decimal | None = None
    data_saldo: date | None = None
    lancamentos: list[LancamentoOfx] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def _campo(texto: str, tag: str) -> str | None:
    """Valor de uma tag, tanto em `<TAG>valor` (OFX 1.x) quanto em `<TAG>valor</TAG>`."""
    achado = re.search(rf"<{tag}>\s*([^<\r\n]*)", texto, flags=re.IGNORECASE)
    if not achado:
        return None
    valor = html.unescape(achado.group(1)).strip()
    return valor or None


def _data(texto: str | None) -> date | None:
    """Usa só AAAAMMDD e ignora hora e fuso, para a data nunca andar um dia."""
    if not texto:
        return None
    achado = re.match(r"(\d{4})(\d{2})(\d{2})", texto)
    if not achado:
        return None
    try:
        return date(int(achado.group(1)), int(achado.group(2)), int(achado.group(3)))
    except ValueError:
        return None


def _valor(texto: str | None) -> Decimal | None:
    """Aceita 1234.56, -1234.56 e também o formato brasileiro 1.234,56."""
    if not texto:
        return None
    limpo = texto.strip().replace(" ", "")
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo)
    except InvalidOperation:
        return None


def _desduplicar_fitids(lancamentos: list[LancamentoOfx]) -> None:
    """Dentro do mesmo arquivo, FITID repetido ganha um sufixo, para continuar único."""
    vistos: Counter[str] = Counter()
    for lancamento in lancamentos:
        vistos[lancamento.fitid] += 1
        if vistos[lancamento.fitid] > 1:
            lancamento.fitid = f"{lancamento.fitid}#{vistos[lancamento.fitid]}"


def ler_extrato(texto: str) -> ExtratoOfx:
    if not re.search(r"<OFX>|OFXHEADER", texto, flags=re.IGNORECASE):
        raise OfxInvalido("O arquivo não parece ser um extrato OFX.")

    extrato = ExtratoOfx(
        banco_id=_campo(texto, "BANKID"),
        conta_id=_campo(texto, "ACCTID"),
        inicio=_data(_campo(texto, "DTSTART")),
        fim=_data(_campo(texto, "DTEND")),
    )

    saldo = re.search(
        r"<LEDGERBAL>(.*?)(?=</LEDGERBAL>|<AVAILBAL>|</STMTRS>|</CCSTMTRS>|\Z)",
        texto,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if saldo:
        extrato.saldo_final = _valor(_campo(saldo.group(1), "BALAMT"))
        extrato.data_saldo = _data(_campo(saldo.group(1), "DTASOF"))

    blocos = re.findall(r"<STMTTRN>(.*?)</STMTTRN>", texto, flags=re.IGNORECASE | re.DOTALL)
    if not blocos:
        raise OfxInvalido("Nenhum lançamento encontrado no arquivo.")

    sem_fitid: Counter[str] = Counter()
    for numero, bloco in enumerate(blocos, start=1):
        data = _data(_campo(bloco, "DTPOSTED"))
        valor = _valor(_campo(bloco, "TRNAMT"))
        if data is None or valor is None:
            extrato.avisos.append(f"Lançamento {numero} ignorado: data ou valor ilegível.")
            continue
        if valor == 0:
            extrato.avisos.append(f"Lançamento {numero} ignorado: valor zero.")
            continue

        memo = _campo(bloco, "MEMO")
        nome = _campo(bloco, "NAME")
        descricao = memo or nome or "Sem descrição"
        historico = nome if (memo and nome and nome != memo) else None

        fitid = _campo(bloco, "FITID")
        if not fitid:
            # Sem FITID, o código sai do conteúdo; o contador separa lançamentos idênticos
            base = f"{data.isoformat()}|{valor}|{descricao}"
            sem_fitid[base] += 1
            resumo = hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]
            fitid = f"H:{resumo}-{sem_fitid[base]}"

        extrato.lancamentos.append(LancamentoOfx(fitid, data, valor, descricao, historico))

    _desduplicar_fitids(extrato.lancamentos)
    if not extrato.lancamentos:
        raise OfxInvalido("Nenhum lançamento válido encontrado no arquivo.")
    return extrato
