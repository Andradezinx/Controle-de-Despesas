def criar_empresa(client, nome="Empresa A"):
    return client.post("/empresas/", json={"nome": nome})


def criar_categoria(client, nome="Pessoal", **extra):
    return client.post("/categorias/", json={"nome": nome, **extra})


def test_criar_e_listar_empresas(client):
    assert criar_empresa(client, "Empresa A").status_code == 201
    criar_empresa(client, "Empresa B")
    nomes = [e["nome"] for e in client.get("/empresas/").json()]
    assert nomes == ["Empresa A", "Empresa B"]


def test_empresa_duplicada_e_recusada(client):
    criar_empresa(client)
    assert criar_empresa(client).status_code == 400


def test_criar_conta_da_empresa(client):
    empresa_id = criar_empresa(client).json()["id"]
    resposta = client.post(
        f"/empresas/{empresa_id}/contas", json={"nome": "Conta principal", "tipo": "banco"}
    )
    assert resposta.status_code == 201
    assert resposta.json()["empresa_id"] == empresa_id
    assert len(client.get(f"/empresas/{empresa_id}/contas").json()) == 1


def test_tipo_de_conta_invalido(client):
    empresa_id = criar_empresa(client).json()["id"]
    resposta = client.post(f"/empresas/{empresa_id}/contas", json={"nome": "X", "tipo": "cofre"})
    assert resposta.status_code == 422


def test_conta_em_empresa_inexistente(client):
    resposta = client.post("/empresas/999/contas", json={"nome": "X", "tipo": "banco"})
    assert resposta.status_code == 404


def test_conta_duplicada_na_mesma_empresa(client):
    empresa_id = criar_empresa(client).json()["id"]
    dados = {"nome": "Principal", "tipo": "banco"}
    client.post(f"/empresas/{empresa_id}/contas", json=dados)
    assert client.post(f"/empresas/{empresa_id}/contas", json=dados).status_code == 400


def test_mesma_conta_em_empresas_diferentes(client):
    a = criar_empresa(client, "A").json()["id"]
    b = criar_empresa(client, "B").json()["id"]
    dados = {"nome": "Principal", "tipo": "banco"}
    assert client.post(f"/empresas/{a}/contas", json=dados).status_code == 201
    assert client.post(f"/empresas/{b}/contas", json=dados).status_code == 201


def test_categoria_com_codigo_e_grupo_dre(client):
    resposta = criar_categoria(client, codigo="DESP PES", grupo_dre="Despesas administrativas")
    assert resposta.status_code == 201
    assert resposta.json()["codigo"] == "DESP PES"


def test_codigo_de_categoria_duplicado(client):
    criar_categoria(client, "Pessoal", codigo="DESP PES")
    assert criar_categoria(client, "Outra", codigo="DESP PES").status_code == 400


def nova_transacao(client, categoria_id, **extra):
    dados = {
        "descricao": "Pix recebido",
        "valor": 100.0,
        "data": "2026-12-10",
        "tipo": "receita",
        "categoria_id": categoria_id,
    }
    dados.update(extra)
    return client.post("/transacoes/", json=dados)


def test_transacao_com_empresa_conta_fornecedor_e_historico(client):
    cat = criar_categoria(client).json()["id"]
    empresa = criar_empresa(client).json()["id"]
    conta = client.post(
        f"/empresas/{empresa}/contas", json={"nome": "Principal", "tipo": "banco"}
    ).json()["id"]
    resposta = nova_transacao(
        client, cat, empresa_id=empresa, conta_id=conta,
        fornecedor="Cliente Exemplo", historico="PIX RECEB.OUTRA IF",
    )
    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["empresa_id"] == empresa and corpo["fornecedor"] == "Cliente Exemplo"


def test_conta_de_outra_empresa_e_recusada(client):
    cat = criar_categoria(client).json()["id"]
    a = criar_empresa(client, "A").json()["id"]
    b = criar_empresa(client, "B").json()["id"]
    conta_de_a = client.post(
        f"/empresas/{a}/contas", json={"nome": "Principal", "tipo": "banco"}
    ).json()["id"]
    resposta = nova_transacao(client, cat, empresa_id=b, conta_id=conta_de_a)
    assert resposta.status_code == 400


def test_transacao_com_empresa_inexistente(client):
    cat = criar_categoria(client).json()["id"]
    assert nova_transacao(client, cat, empresa_id=999).status_code == 404
