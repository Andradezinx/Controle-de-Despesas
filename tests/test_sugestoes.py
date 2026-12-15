import pytest

from app import sugestoes
from app.sugestoes import Exemplo, Motor

ENERGIA, PESSOAL, ALUGUEL = 1, 2, 3


def despesa(texto, categoria):
    return Exemplo("despesa", texto, categoria)


# ---------- normalização e documentos ----------
def test_normalizar_tira_acento_numero_data_e_pontuacao():
    assert sugestoes.normalizar("Pagamento Pix ***.526.168-** parcela 3 em 05/11 - Água!") == "pagamento pix parcela em agua"


def test_normalizar_remove_cnpj_com_espaco():
    assert sugestoes.normalizar("PIX 51.670.579 0001-30 pagamento Leonardo") == "pix pagamento leonardo"


def test_documento_cnpj_em_formatos_diferentes_gera_a_mesma_chave():
    a = sugestoes.extrair_documento("51.670.579 0001-30 pagamento")
    b = sugestoes.extrair_documento("CNPJ 51.670.579/0001-30")
    c = sugestoes.extrair_documento("51670579000130")
    assert a == b == c == "cnpj:51670579000130"


def test_cpf_mascarado_e_completo_geram_a_mesma_chave():
    assert sugestoes.extrair_documento("Pix ***.526.168-** x") == "cpf:526168"
    assert sugestoes.extrair_documento("Pix 123.526.168-09 x") == "cpf:526168"


def test_sem_documento():
    assert sugestoes.extrair_documento("PIX RECEBIDO cliente") is None


# ---------- regra 1: mesma descrição ----------
def test_mesma_descricao_repetida_da_confianca_alta():
    motor = Motor([despesa("COPEL energia", ENERGIA), despesa("copel  ENERGIA", ENERGIA)])
    s = motor.sugerir("despesa", "Copel energia 12/11")
    assert (s.categoria_id, s.confianca) == (ENERGIA, "alta")


def test_descricao_vista_uma_vez_da_confianca_media():
    motor = Motor([despesa("COPEL energia", ENERGIA)])
    assert motor.sugerir("despesa", "COPEL energia").confianca == "media"


def test_numeros_e_datas_nao_atrapalham_a_descricao():
    motor = Motor([despesa("Parcela 3 do site 05/11", PESSOAL)])
    assert motor.sugerir("despesa", "Parcela 4 do site 05/12").categoria_id == PESSOAL


def test_descricao_com_classificacoes_diferentes_nao_sugere():
    motor = Motor([despesa("Pix fornecedor", ENERGIA), despesa("Pix fornecedor", PESSOAL)])
    s = motor.sugerir("despesa", "Pix fornecedor")
    assert s.categoria_id is None and s.ambigua


def test_sem_pista_devolve_none():
    motor = Motor([despesa("COPEL energia", ENERGIA)])
    assert motor.sugerir("despesa", "Assunto totalmente novo") is None


def test_sem_historico_devolve_none():
    assert Motor([]).sugerir("despesa", "qualquer coisa") is None


def test_receita_e_despesa_nao_se_misturam():
    motor = Motor([Exemplo("receita", "Pix cliente", ENERGIA)])
    assert motor.sugerir("despesa", "Pix cliente") is None
    assert motor.sugerir("receita", "Pix cliente").categoria_id == ENERGIA


# ---------- regra 2: CPF/CNPJ ----------
def test_mesmo_documento_com_descricao_nova():
    exemplos = [despesa(f"Pagamento Pix ***.866.929-** salario mes {i}x", PESSOAL) for i in range(3)]
    motor = Motor(exemplos)
    s = motor.sugerir("despesa", "Pagamento Pix ***.866.929-** 13o salario")
    assert (s.categoria_id, s.confianca) == (PESSOAL, "alta")


def test_documento_visto_poucas_vezes_da_confianca_media():
    motor = Motor([despesa("Pix ***.866.929-** salario", PESSOAL)])
    assert motor.sugerir("despesa", "Pix ***.866.929-** outra coisa").confianca == "media"


def test_documento_com_classificacoes_diferentes_nao_sugere():
    motor = Motor([despesa("Pix ***.044.939-** ajuda", PESSOAL), despesa("Pix ***.044.939-** obra", ALUGUEL)])
    s = motor.sugerir("despesa", "Pix ***.044.939-** assunto novo")
    assert s.categoria_id is None and s.ambigua


def test_descricao_exata_resolve_mesmo_quando_o_documento_e_ambiguo():
    motor = Motor([
        despesa("Pix ***.044.939-** ajuda de custo", PESSOAL),
        despesa("Pix ***.044.939-** ajuda de custo", PESSOAL),
        despesa("Pix ***.044.939-** pos obra", ALUGUEL),
    ])
    s = motor.sugerir("despesa", "Pix ***.044.939-** ajuda de custo")
    assert (s.categoria_id, s.confianca) == (PESSOAL, "alta")


# ---------- regra 3: palavras ----------
def historico_com_copel():
    exemplos = [despesa(f"Boleto copel conta {i}", ENERGIA) for i in range(4)]
    exemplos += [despesa(f"Pagamento qualquer coisa {nome}", PESSOAL) for nome in
                 ["alfa", "beta", "gama", "delta", "epsilon", "zeta"]]
    return exemplos


def test_palavra_que_sempre_leva_a_mesma_classificacao():
    s = Motor(historico_com_copel()).sugerir("despesa", "Debito automatico copel fevereiro")
    assert (s.categoria_id, s.confianca) == (ENERGIA, "baixa")
    assert "copel" in s.motivo


def test_palavra_muito_comum_nao_serve_de_pista():
    # "pagamento" aparece em 6 dos 10 exemplos (mais da metade): não informa nada
    assert Motor(historico_com_copel()).sugerir("despesa", "Pagamento sem relacao nenhuma") is None


def test_historico_pequeno_nao_usa_palavras():
    exemplos = [despesa(f"Boleto copel conta {i}", ENERGIA) for i in range(4)]  # só 4 exemplos
    assert Motor(exemplos).sugerir("despesa", "Debito automatico copel fevereiro") is None


def test_palavras_que_apontam_para_lados_diferentes_nao_sugerem():
    exemplos = historico_com_copel() + [despesa(f"Parcela aluguel sala {i}", ALUGUEL) for i in range(4)]
    s = Motor(exemplos).sugerir("despesa", "copel aluguel janeiro")
    assert s.categoria_id is None and s.ambigua


# ---------- API ----------
OFX_COPEL = """OFXHEADER:100
<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20261003<TRNAMT>-100.00<FITID>a1<MEMO>COPEL energia</STMTTRN>
<STMTTRN><DTPOSTED>20261103<TRNAMT>-110.00<FITID>a2<MEMO>COPEL energia</STMTTRN>
<STMTTRN><DTPOSTED>20261203<TRNAMT>-120.00<FITID>a3<MEMO>COPEL energia</STMTTRN>
</BANKTRANLIST></OFX>"""

OFX_NOVO = """OFXHEADER:100
<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20270103<TRNAMT>-130.00<FITID>b1<MEMO>COPEL energia</STMTTRN>
<STMTTRN><DTPOSTED>20270104<TRNAMT>-99.00<FITID>b2<MEMO>Assunto nunca visto</STMTTRN>
</BANKTRANLIST></OFX>"""


@pytest.fixture()
def conta(client, empresa):
    return client.post(
        f"/empresas/{empresa}/contas", json={"nome": "Principal", "tipo": "banco"}
    ).json()["id"]


def importar(client, empresa_id, conta_id, conteudo):
    return client.post(
        "/ofx/importar", json={"empresa_id": empresa_id, "conta_id": conta_id, "conteudo": conteudo}
    )


def pendentes(client, empresa_id):
    return client.get("/transacoes/pendentes", params={"empresa_id": empresa_id}).json()


def aprender_energia(client, empresa, conta):
    """Importa três contas de energia e classifica todas: é o 'treino' do motor."""
    importar(client, empresa, conta, OFX_COPEL)
    categoria = client.post("/categorias/", json={"nome": "ENERGIA", "codigo": "ENER"}).json()["id"]
    ids = [t["id"] for t in pendentes(client, empresa)]
    client.post("/transacoes/classificar", json={"empresa_id": empresa, "categoria_id": categoria, "transacao_ids": ids})
    return categoria


def test_api_sugere_com_base_no_que_ja_foi_classificado(client, empresa, conta):
    categoria = aprender_energia(client, empresa, conta)
    importar(client, empresa, conta, OFX_NOVO)

    resposta = client.get("/transacoes/sugestoes", params={"empresa_id": empresa}).json()
    assert resposta["sem_sugestao"] == 1 and resposta["ambiguas"] == 0
    assert len(resposta["sugestoes"]) == 1
    sugestao = resposta["sugestoes"][0]
    assert sugestao["categoria_id"] == categoria and sugestao["confianca"] == "alta"
    assert sugestao["motivo"]


def test_api_sem_historico_nao_sugere_nada(client, empresa, conta):
    importar(client, empresa, conta, OFX_NOVO)
    resposta = client.get("/transacoes/sugestoes", params={"empresa_id": empresa}).json()
    assert resposta == {"sugestoes": [], "ambiguas": 0, "sem_sugestao": 2}


def test_api_historico_de_uma_empresa_nao_sugere_para_outra(client, empresa, conta):
    aprender_energia(client, empresa, conta)
    outra = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    conta_b = client.post(f"/empresas/{outra}/contas", json={"nome": "Principal", "tipo": "banco"}).json()["id"]
    importar(client, outra, conta_b, OFX_NOVO)
    assert client.get("/transacoes/sugestoes", params={"empresa_id": outra}).json()["sugestoes"] == []


def test_api_aplicar_so_as_de_confianca_alta(client, empresa, conta):
    aprender_energia(client, empresa, conta)
    importar(client, empresa, conta, OFX_NOVO)

    resposta = client.post("/transacoes/aplicar-sugestoes", json={"empresa_id": empresa})
    assert resposta.json() == {"aplicadas": 1}
    restantes = pendentes(client, empresa)
    assert [t["descricao"] for t in restantes] == ["Assunto nunca visto"]


def test_api_confianca_media_nao_e_aplicada_automaticamente(client, empresa, conta):
    importar(client, empresa, conta, OFX_COPEL.replace(
        '<STMTTRN><DTPOSTED>20261103<TRNAMT>-110.00<FITID>a2<MEMO>COPEL energia</STMTTRN>\n', "").replace(
        '<STMTTRN><DTPOSTED>20261203<TRNAMT>-120.00<FITID>a3<MEMO>COPEL energia</STMTTRN>\n', ""))
    categoria = client.post("/categorias/", json={"nome": "ENERGIA"}).json()["id"]
    unico = pendentes(client, empresa)[0]["id"]
    client.post("/transacoes/classificar", json={"empresa_id": empresa, "categoria_id": categoria, "transacao_ids": [unico]})
    importar(client, empresa, conta, OFX_NOVO)  # "COPEL energia" já foi vista uma vez só

    sugestoes_api = client.get("/transacoes/sugestoes", params={"empresa_id": empresa}).json()["sugestoes"]
    assert [s["confianca"] for s in sugestoes_api] == ["media"]
    assert client.post("/transacoes/aplicar-sugestoes", json={"empresa_id": empresa}).json() == {"aplicadas": 0}


def test_api_empresa_inexistente(client):
    assert client.post("/transacoes/aplicar-sugestoes", json={"empresa_id": 999}).status_code == 404
    assert client.get("/transacoes/sugestoes").status_code == 422
