def criar_categoria(client, nome="Alimentação"):
    resposta = client.post("/categorias/", json={"nome": nome})
    return resposta.json()["id"]


def nova_transacao(client, categoria_id, **extra):
    dados = {
        "descricao": "Teste",
        "valor": 10.0,
        "data": "2026-12-10",
        "tipo": "despesa",
        "categoria_id": categoria_id,
    }
    dados.update(extra)
    return client.post("/transacoes/", json=dados)


def test_definir_meta(client):
    cat = criar_categoria(client)
    resposta = client.put("/metas/", json={"categoria_id": cat, "valor": 300})
    assert resposta.status_code == 200
    assert resposta.json()["valor"] == 300


def test_redefinir_meta_atualiza_em_vez_de_duplicar(client):
    cat = criar_categoria(client)
    client.put("/metas/", json={"categoria_id": cat, "valor": 300})
    client.put("/metas/", json={"categoria_id": cat, "valor": 500})
    metas = client.get("/metas/").json()
    assert len(metas) == 1
    assert metas[0]["valor"] == 500


def test_meta_com_categoria_inexistente(client):
    resposta = client.put("/metas/", json={"categoria_id": 999, "valor": 100})
    assert resposta.status_code == 404


def test_status_meta_estourada(client):
    cat = criar_categoria(client)
    client.put("/metas/", json={"categoria_id": cat, "valor": 100})
    nova_transacao(client, cat, valor=60)
    nova_transacao(client, cat, valor=70)

    resposta = client.get("/metas/status", params={"ano": 2026, "mes": 12})
    meta = resposta.json()[0]

    assert meta["gasto"] == 130
    assert meta["percentual"] == 130.0
    assert meta["estourou"] is True


def test_status_ignora_gastos_de_outro_mes(client):
    cat = criar_categoria(client)
    client.put("/metas/", json={"categoria_id": cat, "valor": 100})
    nova_transacao(client, cat, valor=90, data="2026-11-20")

    meta = client.get("/metas/status", params={"ano": 2026, "mes": 12}).json()[0]
    assert meta["gasto"] == 0
    assert meta["estourou"] is False


def test_evolucao_anual(client):
    cat = criar_categoria(client)
    nova_transacao(client, cat, tipo="receita", valor=1000, data="2026-01-10")
    nova_transacao(client, cat, tipo="despesa", valor=200, data="2026-01-20")
    nova_transacao(client, cat, tipo="despesa", valor=50, data="2026-03-05")

    dados = client.get("/relatorios/evolucao", params={"ano": 2026}).json()

    assert len(dados) == 12
    assert dados[0]["receitas"] == 1000
    assert dados[0]["despesas"] == 200
    assert dados[1]["despesas"] == 0
    assert dados[2]["despesas"] == 50