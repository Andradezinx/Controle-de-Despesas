import pytest

OFX = """OFXHEADER:100
<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20261103<TRNAMT>-100.00<FITID>1<MEMO>COPEL energia</STMTTRN>
<STMTTRN><DTPOSTED>20261104<TRNAMT>-50.00<FITID>2<MEMO>COPEL energia</STMTTRN>
<STMTTRN><DTPOSTED>20261105<TRNAMT>3000.00<FITID>3<MEMO>PIX cliente</STMTTRN>
</BANKTRANLIST></OFX>"""


@pytest.fixture()
def conta(client, empresa):
    return client.post(
        f"/empresas/{empresa}/contas", json={"nome": "Principal", "tipo": "banco"}
    ).json()["id"]


def importar(client, empresa_id, conta_id, conteudo=OFX):
    return client.post(
        "/ofx/importar",
        json={"empresa_id": empresa_id, "conta_id": conta_id, "conteudo": conteudo},
    )


def pendentes(client, empresa_id):
    return client.get("/transacoes/pendentes", params={"empresa_id": empresa_id})


def classificar(client, empresa_id, categoria_id, ids):
    return client.post(
        "/transacoes/classificar",
        json={"empresa_id": empresa_id, "categoria_id": categoria_id, "transacao_ids": ids},
    )


def criar_classificacao(client, nome="ENERGIA ELÉTRICA", codigo="ENER ELET"):
    return client.post("/categorias/", json={"nome": nome, "codigo": codigo}).json()["id"]


def test_pendentes_sem_nenhuma_importacao(client, empresa):
    resposta = pendentes(client, empresa)
    assert resposta.status_code == 200
    assert resposta.json() == []


def test_pendentes_lista_o_que_foi_importado_em_ordem_de_data(client, empresa, conta):
    importar(client, empresa, conta)
    lista = pendentes(client, empresa).json()
    assert [t["descricao"] for t in lista] == ["COPEL energia", "COPEL energia", "PIX cliente"]


def test_pendentes_exige_empresa(client):
    assert client.get("/transacoes/pendentes").status_code == 422


def test_pendentes_separa_as_empresas(client, empresa, conta):
    outra = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    importar(client, empresa, conta)
    assert pendentes(client, outra).json() == []


def test_classificar_em_lote_tira_da_lista_de_pendentes(client, empresa, conta):
    importar(client, empresa, conta)
    categoria = criar_classificacao(client)
    ids = [t["id"] for t in pendentes(client, empresa).json() if t["descricao"] == "COPEL energia"]

    resposta = classificar(client, empresa, categoria, ids)
    assert resposta.json() == {"atualizadas": 2}

    restantes = pendentes(client, empresa).json()
    assert [t["descricao"] for t in restantes] == ["PIX cliente"]
    todas = client.get("/transacoes/", params={"empresa_id": empresa}).json()
    assert sum(1 for t in todas if t["categoria_id"] == categoria) == 2


def test_classificacao_aparece_nos_resumos(client, empresa, conta):
    importar(client, empresa, conta)
    categoria = criar_classificacao(client)
    ids = [t["id"] for t in pendentes(client, empresa).json() if t["tipo"] == "despesa"]
    classificar(client, empresa, categoria, ids)

    resumo = client.get(
        "/transacoes/resumo", params={"empresa_id": empresa, "ano": 2026, "mes": 11}
    ).json()
    por_categoria = {g["categoria"]: g["total"] for g in resumo["despesas_por_categoria"]}
    assert por_categoria == {"ENERGIA ELÉTRICA": 150.0}


def test_nao_mexe_em_lancamentos_de_outra_empresa(client, empresa, conta):
    outra = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    importar(client, empresa, conta)
    categoria = criar_classificacao(client)
    ids = [t["id"] for t in pendentes(client, empresa).json()]

    resposta = classificar(client, outra, categoria, ids)  # ids da empresa A, pedido da B
    assert resposta.json() == {"atualizadas": 0}
    assert len(pendentes(client, empresa).json()) == 3


def test_classificar_ids_repetidos_conta_uma_vez(client, empresa, conta):
    importar(client, empresa, conta)
    categoria = criar_classificacao(client)
    id_ = pendentes(client, empresa).json()[0]["id"]
    assert classificar(client, empresa, categoria, [id_, id_]).json() == {"atualizadas": 1}


def test_classificar_com_categoria_ou_empresa_inexistente(client, empresa, conta):
    importar(client, empresa, conta)
    categoria = criar_classificacao(client)
    id_ = pendentes(client, empresa).json()[0]["id"]
    assert classificar(client, empresa, 999, [id_]).status_code == 404
    assert classificar(client, 999, categoria, [id_]).status_code == 404


def test_classificar_sem_nenhum_id_e_recusado(client, empresa):
    categoria = criar_classificacao(client)
    assert classificar(client, empresa, categoria, []).status_code == 422
