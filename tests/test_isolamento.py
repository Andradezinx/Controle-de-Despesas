"""Garante que os números de uma empresa nunca aparecem em outra."""
import pytest


@pytest.fixture()
def duas_empresas(client):
    a = client.post("/empresas/", json={"nome": "Empresa A"}).json()["id"]
    b = client.post("/empresas/", json={"nome": "Empresa B"}).json()["id"]
    return a, b


def lancar(client, empresa_id, categoria_id, valor, tipo="despesa"):
    return client.post(
        "/transacoes/",
        json={
            "descricao": "Teste",
            "valor": valor,
            "data": "2026-12-10",
            "tipo": tipo,
            "categoria_id": categoria_id,
            "empresa_id": empresa_id,
        },
    )


def test_listagem_separa_as_empresas(client, duas_empresas):
    a, b = duas_empresas
    cat = client.post("/categorias/", json={"nome": "Geral"}).json()["id"]
    lancar(client, a, cat, 100)
    lancar(client, a, cat, 50)
    lancar(client, b, cat, 7)

    assert len(client.get("/transacoes/", params={"empresa_id": a}).json()) == 2
    assert len(client.get("/transacoes/", params={"empresa_id": b}).json()) == 1


def test_resumo_separa_as_empresas(client, duas_empresas):
    a, b = duas_empresas
    cat = client.post("/categorias/", json={"nome": "Geral"}).json()["id"]
    lancar(client, a, cat, 1000, tipo="receita")
    lancar(client, a, cat, 300)
    lancar(client, b, cat, 20)

    def resumo(empresa_id):
        return client.get(
            "/transacoes/resumo", params={"empresa_id": empresa_id, "ano": 2026, "mes": 12}
        ).json()

    assert resumo(a)["saldo"] == 700
    assert resumo(b)["total_receitas"] == 0
    assert resumo(b)["total_despesas"] == 20


def test_evolucao_separa_as_empresas(client, duas_empresas):
    a, b = duas_empresas
    cat = client.post("/categorias/", json={"nome": "Geral"}).json()["id"]
    lancar(client, a, cat, 500)

    def despesas_de_dezembro(empresa_id):
        dados = client.get(
            "/relatorios/evolucao", params={"empresa_id": empresa_id, "ano": 2026}
        ).json()
        return dados[11]["despesas"]

    assert despesas_de_dezembro(a) == 500
    assert despesas_de_dezembro(b) == 0


def test_cada_empresa_tem_a_sua_meta_na_mesma_categoria(client, duas_empresas):
    a, b = duas_empresas
    cat = client.post("/categorias/", json={"nome": "Geral"}).json()["id"]
    client.put("/metas/", json={"empresa_id": a, "categoria_id": cat, "valor": 100})
    client.put("/metas/", json={"empresa_id": b, "categoria_id": cat, "valor": 900})
    lancar(client, a, cat, 150)

    metas_a = client.get("/metas/", params={"empresa_id": a}).json()
    metas_b = client.get("/metas/", params={"empresa_id": b}).json()
    assert [m["valor"] for m in metas_a] == [100]
    assert [m["valor"] for m in metas_b] == [900]

    def status(empresa_id):
        return client.get(
            "/metas/status", params={"empresa_id": empresa_id, "ano": 2026, "mes": 12}
        ).json()[0]

    assert status(a)["estourou"] is True
    assert status(b)["gasto"] == 0
    assert status(b)["estourou"] is False
