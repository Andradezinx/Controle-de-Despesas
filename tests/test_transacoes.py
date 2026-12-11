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


def test_criar_transacao(client):
    cat = criar_categoria(client)
    resposta = nova_transacao(client, cat, descricao="Almoço", valor=32.5)
    assert resposta.status_code == 201
    assert resposta.json()["descricao"] == "Almoço"


def test_valor_negativo_e_recusado(client):
    cat = criar_categoria(client)
    resposta = nova_transacao(client, cat, valor=-5)
    assert resposta.status_code == 422


def test_categoria_inexistente(client):
    resposta = nova_transacao(client, 999)
    assert resposta.status_code == 404


def test_excluir_transacao(client):
    cat = criar_categoria(client)
    id_ = nova_transacao(client, cat).json()["id"]
    assert client.delete(f"/transacoes/{id_}").status_code == 204
    assert client.get(f"/transacoes/{id_}").status_code == 404


def test_filtro_por_tipo(client):
    cat = criar_categoria(client)
    nova_transacao(client, cat, tipo="despesa")
    nova_transacao(client, cat, tipo="receita", valor=500)
    resposta = client.get("/transacoes/", params={"tipo": "receita"})
    assert len(resposta.json()) == 1
    assert resposta.json()[0]["tipo"] == "receita"


def test_filtro_por_periodo(client):
    cat = criar_categoria(client)
    nova_transacao(client, cat, data="2026-11-05")
    nova_transacao(client, cat, data="2026-12-10")
    resposta = client.get(
        "/transacoes/", params={"data_inicio": "2026-12-01", "data_fim": "2026-12-31"}
    )
    assert len(resposta.json()) == 1


def test_resumo_mensal(client):
    cat = criar_categoria(client)
    nova_transacao(client, cat, tipo="receita", valor=1000, data="2026-12-05")
    nova_transacao(client, cat, tipo="despesa", valor=200, data="2026-12-10")
    nova_transacao(client, cat, tipo="despesa", valor=50, data="2026-12-15")
    nova_transacao(client, cat, tipo="despesa", valor=999, data="2026-11-20")  # outro mês

    resposta = client.get("/transacoes/resumo", params={"ano": 2026, "mes": 12})
    dados = resposta.json()

    assert resposta.status_code == 200
    assert dados["total_receitas"] == 1000
    assert dados["total_despesas"] == 250
    assert dados["saldo"] == 750
    assert dados["despesas_por_categoria"][0]["categoria"] == "Alimentação"