def test_importar_csv_basico(client):
    csv = (
        "data,descricao,valor,tipo,categoria\n"
        "2026-12-01,Salário,3000.00,receita,Salário\n"
        "2026-12-03,Mercado,250.90,despesa,Alimentação\n"
    )
    resposta = client.post("/transacoes/importar", json={"conteudo": csv})

    assert resposta.status_code == 200
    assert resposta.json()["importadas"] == 2
    assert resposta.json()["erros"] == []
    assert len(client.get("/transacoes/").json()) == 2
    assert len(client.get("/categorias/").json()) == 2


def test_importar_csv_ponto_e_virgula_e_formato_brasileiro(client):
    csv = (
        "data;descricao;valor;categoria\n"
        "05/12/2026;Aluguel;-1.234,56;Moradia\n"
        "06/12/2026;Freela;800,00;Trabalho\n"
    )
    resposta = client.post("/transacoes/importar", json={"conteudo": csv})
    assert resposta.json()["importadas"] == 2

    por_descricao = {t["descricao"]: t for t in client.get("/transacoes/").json()}
    assert por_descricao["Aluguel"]["tipo"] == "despesa"
    assert por_descricao["Aluguel"]["valor"] == 1234.56
    assert por_descricao["Freela"]["tipo"] == "receita"


def test_importar_csv_reporta_linhas_invalidas(client):
    csv = (
        "data,descricao,valor\n"
        "2026-12-01,Ok,10\n"
        "nao-e-data,Ruim,10\n"
        "2026-12-02,,10\n"
    )
    resposta = client.post("/transacoes/importar", json={"conteudo": csv})
    dados = resposta.json()

    assert dados["importadas"] == 1
    assert len(dados["erros"]) == 2
    assert dados["erros"][0]["linha"] == 3


def test_importar_csv_sem_colunas_obrigatorias(client):
    resposta = client.post("/transacoes/importar", json={"conteudo": "foo,bar\n1,2\n"})
    assert resposta.status_code == 400