def criar_categoria(client, nome="Alimentação"):
    resposta = client.post("/categorias/", json={"nome": nome})
    return resposta.json()["id"]


def nova_transacao(client, categoria_id, empresa_id, **extra):
    dados = {
        "descricao": "Teste",
        "valor": 10.0,
        "data": "2026-12-10",
        "tipo": "despesa",
        "categoria_id": categoria_id,
        "empresa_id": empresa_id,
    }
    dados.update(extra)
    return client.post("/transacoes/", json=dados)


def definir_meta(client, empresa_id, categoria_id, valor):
    return client.put(
        "/metas/", json={"empresa_id": empresa_id, "categoria_id": categoria_id, "valor": valor}
    )


def test_definir_meta(client, empresa):
    cat = criar_categoria(client)
    resposta = definir_meta(client, empresa, cat, 300)
    assert resposta.status_code == 200
    assert resposta.json()["valor"] == 300
    assert resposta.json()["empresa_id"] == empresa


def test_redefinir_meta_atualiza_em_vez_de_duplicar(client, empresa):
    cat = criar_categoria(client)
    definir_meta(client, empresa, cat, 300)
    definir_meta(client, empresa, cat, 500)
    metas = client.get("/metas/", params={"empresa_id": empresa}).json()
    assert len(metas) == 1
    assert metas[0]["valor"] == 500


def test_meta_com_categoria_inexistente(client, empresa):
    resposta = definir_meta(client, empresa, 999, 100)
    assert resposta.status_code == 404


def test_meta_com_empresa_inexistente(client):
    cat = criar_categoria(client)
    resposta = definir_meta(client, 999, cat, 100)
    assert resposta.status_code == 404


def test_status_meta_estourada(client, empresa):
    cat = criar_categoria(client)
    definir_meta(client, empresa, cat, 100)
    nova_transacao(client, cat, empresa, valor=60)
    nova_transacao(client, cat, empresa, valor=70)

    resposta = client.get(
        "/metas/status", params={"empresa_id": empresa, "ano": 2026, "mes": 12}
    )
    meta = resposta.json()[0]

    assert meta["gasto"] == 130
    assert meta["percentual"] == 130.0
    assert meta["estourou"] is True


def test_status_ignora_gastos_de_outro_mes(client, empresa):
    cat = criar_categoria(client)
    definir_meta(client, empresa, cat, 100)
    nova_transacao(client, cat, empresa, valor=90, data="2026-11-20")

    meta = client.get(
        "/metas/status", params={"empresa_id": empresa, "ano": 2026, "mes": 12}
    ).json()[0]
    assert meta["gasto"] == 0
    assert meta["estourou"] is False


def test_evolucao_anual(client, empresa):
    cat = criar_categoria(client)
    nova_transacao(client, cat, empresa, tipo="receita", valor=1000, data="2026-01-10")
    nova_transacao(client, cat, empresa, tipo="despesa", valor=200, data="2026-01-20")
    nova_transacao(client, cat, empresa, tipo="despesa", valor=50, data="2026-03-05")

    dados = client.get(
        "/relatorios/evolucao", params={"empresa_id": empresa, "ano": 2026}
    ).json()

    assert len(dados) == 12
    assert dados[0]["receitas"] == 1000
    assert dados[0]["despesas"] == 200
    assert dados[1]["despesas"] == 0
