from datetime import date
from decimal import Decimal

import pytest

from app import ofx

# Extrato inventado, no estilo OFX 1.x (SGML: as tags simples não são fechadas)
OFX_SGML = """OFXHEADER:100
DATA:OFXSGML
VERSION:102
CHARSET:1252

<OFX>
<BANKMSGSRSV1><STMTTRNRS><STMTRS>
<CURDEF>BRL
<BANKACCTFROM><BANKID>756<ACCTID>12345-6<ACCTTYPE>CHECKING</BANKACCTFROM>
<BANKTRANLIST>
<DTSTART>20261101000000[-3:BRT]
<DTEND>20261130000000[-3:BRT]
<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20261103120000[-3:BRT]
<TRNAMT>12000.00
<FITID>A001
<MEMO>PIX RECEB.OUTRA IF CLIENTE EXEMPLO
</STMTTRN>
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20261105000000[-3:BRT]
<TRNAMT>-617.35
<FITID>A002
<MEMO>DEB.TIT.COMPE.EFETI Obra prima
</STMTTRN>
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20261105000000[-3:BRT]
<TRNAMT>-400,00
<FITID>A003
<NAME>PIX EMIT.OUTRA IF
<MEMO>Pagamento Pix fornecedor teste
</STMTTRN>
</BANKTRANLIST>
<LEDGERBAL><BALAMT>51021.02<DTASOF>20261130000000[-3:BRT]</LEDGERBAL>
</STMTRS></STMTTRNRS></BANKMSGSRSV1>
</OFX>
"""

# Mesmo tipo de conteúdo no estilo OFX 2.x (XML, tudo fechado)
OFX_XML = """<?xml version="1.0" encoding="UTF-8"?>
<?OFX OFXHEADER="200" VERSION="211"?>
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS>
<BANKACCTFROM><BANKID>001</BANKID><ACCTID>99-9</ACCTID></BANKACCTFROM>
<BANKTRANLIST>
<STMTTRN><DTPOSTED>20261210</DTPOSTED><TRNAMT>-50.00</TRNAMT><FITID>X1</FITID><MEMO>Papelaria &amp; Cia</MEMO></STMTTRN>
</BANKTRANLIST>
</STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
"""


def lancamento_sem_fitid(valor="-10.00", memo="Teste"):
    return f"<STMTTRN><DTPOSTED>20261201<TRNAMT>{valor}<MEMO>{memo}</STMTTRN>"


def ofx_com(*lancamentos):
    return "OFXHEADER:100\n<OFX><BANKTRANLIST>" + "".join(lancamentos) + "</BANKTRANLIST></OFX>"


# ---------- leitura do arquivo ----------
def test_le_cabecalho_e_saldo():
    extrato = ofx.ler_extrato(OFX_SGML)
    assert extrato.banco_id == "756"
    assert extrato.conta_id == "12345-6"
    assert extrato.inicio == date(2026, 11, 1)
    assert extrato.fim == date(2026, 11, 30)
    assert extrato.saldo_final == Decimal("51021.02")
    assert extrato.data_saldo == date(2026, 11, 30)


def test_le_lancamentos_sgml():
    extrato = ofx.ler_extrato(OFX_SGML)
    assert len(extrato.lancamentos) == 3
    primeiro = extrato.lancamentos[0]
    assert primeiro.fitid == "A001"
    assert primeiro.data == date(2026, 11, 3)  # o fuso não muda o dia
    assert primeiro.valor == Decimal("12000.00")
    assert primeiro.descricao == "PIX RECEB.OUTRA IF CLIENTE EXEMPLO"


def test_valor_negativo_e_virgula_decimal():
    extrato = ofx.ler_extrato(OFX_SGML)
    assert extrato.lancamentos[1].valor == Decimal("-617.35")
    assert extrato.lancamentos[2].valor == Decimal("-400.00")


def test_nome_e_memo_viram_historico_e_descricao():
    ultimo = ofx.ler_extrato(OFX_SGML).lancamentos[2]
    assert ultimo.descricao == "Pagamento Pix fornecedor teste"
    assert ultimo.historico == "PIX EMIT.OUTRA IF"


def test_le_ofx_xml_e_entidades():
    extrato = ofx.ler_extrato(OFX_XML)
    assert extrato.lancamentos[0].descricao == "Papelaria & Cia"
    assert extrato.lancamentos[0].valor == Decimal("-50.00")


def test_valor_brasileiro_com_milhar():
    extrato = ofx.ler_extrato(ofx_com(lancamento_sem_fitid("-1.234,56")))
    assert extrato.lancamentos[0].valor == Decimal("-1234.56")


def test_arquivo_que_nao_e_ofx():
    with pytest.raises(ofx.OfxInvalido):
        ofx.ler_extrato("data,descricao,valor\n2026-12-01,Teste,10\n")


def test_ofx_sem_lancamentos():
    with pytest.raises(ofx.OfxInvalido):
        ofx.ler_extrato("OFXHEADER:100\n<OFX></OFX>")


def test_lancamento_com_valor_zero_ou_data_ruim_gera_aviso():
    texto = ofx_com(
        lancamento_sem_fitid("0.00", "Zerado"),
        "<STMTTRN><DTPOSTED>lixo<TRNAMT>-5.00<MEMO>Data ruim</STMTTRN>",
        lancamento_sem_fitid("-7.00", "Bom"),
    )
    extrato = ofx.ler_extrato(texto)
    assert [l.descricao for l in extrato.lancamentos] == ["Bom"]
    assert len(extrato.avisos) == 2


# ---------- códigos únicos (FITID) ----------
def test_sem_fitid_o_codigo_e_estavel_e_separa_lancamentos_iguais():
    texto = ofx_com(lancamento_sem_fitid("-12500.00", "Pix"), lancamento_sem_fitid("-12500.00", "Pix"))
    primeira = ofx.ler_extrato(texto).lancamentos
    segunda = ofx.ler_extrato(texto).lancamentos
    assert primeira[0].fitid != primeira[1].fitid  # os dois Pix iguais continuam distintos
    assert [l.fitid for l in primeira] == [l.fitid for l in segunda]  # e o código se repete


def test_fitid_repetido_no_mesmo_arquivo_ganha_sufixo():
    um = "<STMTTRN><DTPOSTED>20261201<TRNAMT>-1.00<FITID>77<MEMO>A</STMTTRN>"
    dois = "<STMTTRN><DTPOSTED>20261202<TRNAMT>-2.00<FITID>77<MEMO>B</STMTTRN>"
    fitids = [l.fitid for l in ofx.ler_extrato(ofx_com(um, dois)).lancamentos]
    assert fitids == ["77", "77#2"]


# ---------- API ----------
@pytest.fixture()
def conta(client, empresa):
    resposta = client.post(f"/empresas/{empresa}/contas", json={"nome": "Principal", "tipo": "banco"})
    return resposta.json()["id"]


def corpo(empresa, conta, conteudo=OFX_SGML):
    return {"empresa_id": empresa, "conta_id": conta, "conteudo": conteudo}


def test_previa_mostra_resumo_sem_gravar(client, empresa, conta):
    resposta = client.post("/ofx/previa", json=corpo(empresa, conta))
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["novos"] == 3 and dados["duplicados"] == 0
    assert dados["total_creditos"] == 12000.0
    assert dados["total_debitos"] == 1017.35
    assert dados["saldo_final"] == 51021.02
    assert client.get("/transacoes/", params={"empresa_id": empresa}).json() == []


def test_importar_grava_na_categoria_a_classificar(client, empresa, conta):
    resposta = client.post("/ofx/importar", json=corpo(empresa, conta))
    assert resposta.json()["importadas"] == 3

    transacoes = client.get("/transacoes/", params={"empresa_id": empresa}).json()
    assert len(transacoes) == 3
    categorias = {c["id"]: c["nome"] for c in client.get("/categorias/").json()}
    assert {categorias[t["categoria_id"]] for t in transacoes} == {"A classificar"}
    assert {t["conta_id"] for t in transacoes} == {conta}
    por_descricao = {t["descricao"]: t for t in transacoes}
    assert por_descricao["PIX RECEB.OUTRA IF CLIENTE EXEMPLO"]["tipo"] == "receita"
    assert por_descricao["DEB.TIT.COMPE.EFETI Obra prima"]["tipo"] == "despesa"


def test_importar_duas_vezes_nao_duplica(client, empresa, conta):
    client.post("/ofx/importar", json=corpo(empresa, conta))
    segunda = client.post("/ofx/importar", json=corpo(empresa, conta)).json()
    assert segunda["importadas"] == 0 and segunda["duplicadas"] == 3
    assert len(client.get("/transacoes/", params={"empresa_id": empresa}).json()) == 3

    previa = client.post("/ofx/previa", json=corpo(empresa, conta)).json()
    assert previa["duplicados"] == 3 and previa["novos"] == 0


def test_extrato_parcialmente_novo_importa_so_o_que_falta(client, empresa, conta):
    client.post("/ofx/importar", json=corpo(empresa, conta, ofx_com(
        "<STMTTRN><DTPOSTED>20261201<TRNAMT>-1.00<FITID>1<MEMO>A</STMTTRN>")))
    resposta = client.post("/ofx/importar", json=corpo(empresa, conta, ofx_com(
        "<STMTTRN><DTPOSTED>20261201<TRNAMT>-1.00<FITID>1<MEMO>A</STMTTRN>",
        "<STMTTRN><DTPOSTED>20261202<TRNAMT>-2.00<FITID>2<MEMO>B</STMTTRN>"))).json()
    assert resposta["importadas"] == 1 and resposta["duplicadas"] == 1


def test_mesmo_fitid_em_contas_diferentes_nao_conflita(client, empresa, conta):
    outra = client.post(
        f"/empresas/{empresa}/contas", json={"nome": "Espécie", "tipo": "especie"}
    ).json()["id"]
    client.post("/ofx/importar", json=corpo(empresa, conta))
    resposta = client.post("/ofx/importar", json=corpo(empresa, outra)).json()
    assert resposta["importadas"] == 3


def test_importacao_respeita_a_empresa(client, empresa, conta):
    b = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    client.post("/ofx/importar", json=corpo(empresa, conta))
    assert client.get("/transacoes/", params={"empresa_id": b}).json() == []


def test_conta_de_outra_empresa_e_recusada(client, empresa, conta):
    b = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    assert client.post("/ofx/importar", json=corpo(b, conta)).status_code == 400


def test_empresa_ou_conta_inexistente(client, empresa, conta):
    assert client.post("/ofx/previa", json=corpo(999, conta)).status_code == 404
    assert client.post("/ofx/previa", json=corpo(empresa, 999)).status_code == 404


def test_arquivo_invalido_retorna_400(client, empresa, conta):
    resposta = client.post("/ofx/previa", json=corpo(empresa, conta, "isto não é um OFX"))
    assert resposta.status_code == 400
