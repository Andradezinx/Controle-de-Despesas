def importar(client, empresa_id, csv):
    return client.post("/transacoes/importar", json={"empresa_id": empresa_id, "conteudo": csv})


def listar(client, empresa_id):
    return client.get("/transacoes/", params={"empresa_id": empresa_id}).json()


def test_importar_csv_basico(client, empresa):
    csv = (
        "data,descricao,valor,tipo,categoria\n"
        "2026-12-01,Salário,3000.00,receita,Salário\n"
        "2026-12-03,Mercado,250.90,despesa,Alimentação\n"
    )
    resposta = importar(client, empresa, csv)

    assert resposta.status_code == 200
    assert resposta.json()["importadas"] == 2
    assert resposta.json()["erros"] == []
    assert len(listar(client, empresa)) == 2
    assert len(client.get("/categorias/").json()) == 2


def test_importar_csv_ponto_e_virgula_e_formato_brasileiro(client, empresa):
    csv = (
        "data;descricao;valor;categoria\n"
        "05/12/2026;Aluguel;-1.234,56;Moradia\n"
        "06/12/2026;Freela;800,00;Trabalho\n"
    )
    resposta = importar(client, empresa, csv)
    assert resposta.json()["importadas"] == 2

    por_descricao = {t["descricao"]: t for t in listar(client, empresa)}
    assert por_descricao["Aluguel"]["tipo"] == "despesa"
    assert por_descricao["Aluguel"]["valor"] == 1234.56
    assert por_descricao["Freela"]["tipo"] == "receita"


def test_importar_csv_reporta_linhas_invalidas(client, empresa):
    csv = (
        "data,descricao,valor\n"
        "2026-12-01,Ok,10\n"
        "nao-e-data,Ruim,10\n"
        "2026-12-02,,10\n"
    )
    dados = importar(client, empresa, csv).json()

    assert dados["importadas"] == 1
    assert len(dados["erros"]) == 2
    assert dados["erros"][0]["linha"] == 3


def test_importar_csv_sem_colunas_obrigatorias(client, empresa):
    resposta = importar(client, empresa, "foo,bar\n1,2\n")
    assert resposta.status_code == 400


def test_importar_em_empresa_inexistente(client):
    resposta = importar(client, 999, "data,descricao,valor\n2026-12-01,Ok,10\n")
    assert resposta.status_code == 404


def test_importacao_vai_para_a_empresa_escolhida(client):
    a = client.post("/empresas/", json={"nome": "A"}).json()["id"]
    b = client.post("/empresas/", json={"nome": "B"}).json()["id"]
    importar(client, a, "data,descricao,valor\n2026-12-01,Só da A,10\n")

    assert len(listar(client, a)) == 1
    assert listar(client, b) == []
