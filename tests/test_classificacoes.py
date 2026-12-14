from pathlib import Path

CSV_DO_PROJETO = Path(__file__).parent.parent / "docs" / "classificacoes.csv"


def carregar(client, texto):
    return client.post("/categorias/importar", json={"conteudo": texto})


def por_codigo(client):
    return {c["codigo"]: c for c in client.get("/categorias/").json() if c["codigo"]}


def test_carrega_classificacoes_com_codigo_e_grupo(client):
    resposta = carregar(client, "codigo,nome,grupo_dre\nDESP PES,DESPESA COM PESSOAL,Pessoal\nIMP,IMPOSTOS,\n")
    assert resposta.status_code == 200
    assert resposta.json() == {"criadas": 2, "atualizadas": 0, "erros": []}

    catalogo = por_codigo(client)
    assert catalogo["DESP PES"]["nome"] == "DESPESA COM PESSOAL"
    assert catalogo["DESP PES"]["grupo_dre"] == "Pessoal"
    assert catalogo["IMP"]["grupo_dre"] is None


def test_carregar_de_novo_atualiza_em_vez_de_duplicar(client):
    carregar(client, "codigo,nome,grupo_dre\nIMP,IMPOSTOS,\n")
    resposta = carregar(client, "codigo,nome,grupo_dre\nIMP,IMPOSTOS E TAXAS,Impostos\n").json()
    assert resposta["criadas"] == 0 and resposta["atualizadas"] == 1
    assert len(client.get("/categorias/").json()) == 1
    assert por_codigo(client)["IMP"]["nome"] == "IMPOSTOS E TAXAS"


def test_grupo_em_branco_nao_apaga_o_que_ja_existe(client):
    carregar(client, "codigo,nome,grupo_dre\nIMP,IMPOSTOS,Impostos\n")
    carregar(client, "codigo,nome,grupo_dre\nIMP,IMPOSTOS,\n")
    assert por_codigo(client)["IMP"]["grupo_dre"] == "Impostos"


def test_aceita_ponto_e_virgula_e_bom_do_excel(client):
    resposta = carregar(client, "\ufeffcodigo;nome;grupo_dre\nALUG;ALUGUEL;\n")
    assert resposta.json()["criadas"] == 1


def test_adota_categoria_existente_sem_codigo(client):
    client.post("/categorias/", json={"nome": "ALUGUEL"})
    resposta = carregar(client, "codigo,nome\nALUG,ALUGUEL\n").json()
    assert resposta["criadas"] == 0 and resposta["atualizadas"] == 1
    assert len(client.get("/categorias/").json()) == 1
    assert "ALUG" in por_codigo(client)


def test_nome_ja_ligado_a_outro_codigo_vira_erro(client):
    carregar(client, "codigo,nome\nALUG,ALUGUEL\n")
    resposta = carregar(client, "codigo,nome\nALUG2,ALUGUEL\n").json()
    assert resposta["criadas"] == 0
    assert resposta["erros"][0]["linha"] == 2


def test_linhas_invalidas_sao_reportadas_e_as_boas_entram(client):
    texto = "codigo,nome\nOK,Valida\n,Sem codigo\nSEM NOME,\n\nX," + "n" * 51 + "\n"
    resposta = carregar(client, texto).json()
    assert resposta["criadas"] == 1
    assert [e["linha"] for e in resposta["erros"]] == [3, 4, 6]


def test_codigo_repetido_no_mesmo_csv_atualiza_a_mesma_classificacao(client):
    resposta = carregar(client, "codigo,nome\nIMP,IMPOSTOS\nIMP,IMPOSTOS E TAXAS\n").json()
    assert resposta["criadas"] == 1 and resposta["atualizadas"] == 1


def test_csv_sem_as_colunas_necessarias(client):
    assert carregar(client, "foo,bar\n1,2\n").status_code == 400


def test_csv_do_projeto_carrega_sem_erros(client):
    resposta = carregar(client, CSV_DO_PROJETO.read_text(encoding="utf-8")).json()
    assert resposta["erros"] == []
    assert resposta["criadas"] == 43
    assert {"DESP PES", "ADM OB", "SAIDA N ID"} <= set(por_codigo(client))
