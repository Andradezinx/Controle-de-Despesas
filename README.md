# Controle de Despesas

Aplicação web para controle de receitas e despesas pessoais, com API em Python (FastAPI) e interface em HTML, CSS e JavaScript.

**Demonstração online:** https://controle-de-despesas-v9rl.onrender.com

> Hospedado no plano gratuito do Render: a primeira visita após um período parado pode levar cerca de 1 minuto para carregar, e os dados de exemplo são recriados de tempos em tempos.

![Tela principal](docs/tela-principal-atualizada.png)

## Funcionalidades

- Interface responsiva (computador e celular), com tema claro e escuro e navegação entre as seções
- Várias empresas: seletor no topo da tela, e cada empresa tem as suas transações, metas, resumos e gráficos
- Importação de extrato bancário em OFX: prévia antes de gravar, e importar o mesmo arquivo de novo não duplica lançamentos
- Tela de revisão: lançamentos importados ficam em "A classificar" e são classificados em lote, com filtro por texto
- Sugestão automática de classificação, só com regras e histórico (mesma descrição, mesmo CPF/CNPJ, palavras recorrentes), com nível de confiança e o motivo de cada sugestão
- Contas por empresa (conta corrente ou espécie) e campos de fornecedor e histórico do banco
- Cadastro de categorias e de transações (receitas e despesas), com edição e exclusão
- Filtros de transações por período, categoria e tipo
- Resumo mensal com total de receitas, despesas, saldo e gastos por categoria
- Gráficos de gastos por categoria e de evolução de receitas e despesas no ano
- Metas mensais de gasto por categoria, com alerta quando o gasto chega perto do limite ou o ultrapassa
- Importação de extrato em CSV, com relatório das linhas que não puderam ser importadas
- Validação dos dados de entrada
- Testes automatizados com banco de dados em memória
- Documentação interativa da API gerada automaticamente
- Deploy online com dados de demonstração

## Gráficos

![Gráficos](docs/graficos-atualizados.png)

Gráfico de rosca com os gastos por categoria no mês selecionado e gráfico de barras com receitas e despesas de cada mês do ano.

## Metas de gasto e importação de extrato

![Metas e importação de extrato](docs/metas-extratos-atualizados.png)

### Metas

A barra de cada meta fica verde, amarela (a partir de 80% do limite) ou vermelha (limite ultrapassado).

### Importação de extrato (CSV)

Colunas obrigatórias: `data`, `descricao` e `valor`. Colunas opcionais: `tipo` (receita ou despesa) e `categoria`.

- Aceita separador `,` ou `;`
- Aceita datas em `AAAA-MM-DD` ou `DD/MM/AAAA`
- Aceita valores como `1234.56` ou `1.234,56`
- Sem a coluna `tipo`, valores negativos viram despesa e positivos viram receita
- Categorias que ainda não existem são criadas automaticamente
- Linhas com problema são ignoradas e listadas com o motivo

Exemplo de arquivo: [`docs/exemplo-extrato.csv`](docs/exemplo-extrato.csv)

## Tecnologias

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pytest
- HTML, CSS e JavaScript
- Chart.js
- Render (hospedagem)

## Como rodar

```bash
git clone https://github.com/Andradezinx/Controle-de-Despesas.git
cd Controle-de-Despesas
python -m venv venv
source venv/Scripts/activate   # no Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head          # cria/atualiza o banco
uvicorn app.main:app --reload
```

- Interface web: http://127.0.0.1:8000
- Documentação da API: http://127.0.0.1:8000/docs

> Se você já tinha um `despesas.db` de antes do Alembic, rode `alembic stamp 0001` uma vez antes do `alembic upgrade head`.

Para carregar o catálogo de classificações (códigos como `DESP PES`):

```bash
python -m app.classificacoes docs/classificacoes.csv
```

## Como rodar os testes

```bash
python -m pytest -v
```

## Deploy

O projeto está publicado no Render, com estas configurações:

- **Build:** `pip install -r requirements.txt`
- **Start:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Variáveis de ambiente:** `DEMO_DATA=1` (cria dados de exemplo quando o banco está vazio) e `PYTHON_VERSION`

Como o plano gratuito não guarda arquivos entre reinícios, o banco SQLite é recriado de tempos em tempos e os dados de exemplo voltam sozinhos.

## Endpoints principais

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/empresas/` | Cria uma empresa |
| GET | `/empresas/` | Lista as empresas |
| POST | `/empresas/{id}/contas` | Cria uma conta da empresa |
| GET | `/empresas/{id}/contas` | Lista as contas da empresa |
| POST | `/categorias/importar` | Carrega o catálogo de classificações a partir de um CSV (`codigo`, `nome`, `grupo_dre`); rodar de novo atualiza, não duplica |
| POST | `/categorias/` | Cria uma categoria (aceita `codigo` e `grupo_dre`) |
| GET | `/categorias/` | Lista as categorias |
| POST | `/transacoes/` | Cria uma transação |
| POST | `/ofx/previa` | Lê um extrato OFX e mostra o que seria importado (não grava) |
| POST | `/ofx/importar` | Importa o extrato OFX para uma conta da empresa, na categoria "A classificar" |
| GET | `/transacoes/pendentes` | Lançamentos da empresa ainda em "A classificar" (`empresa_id`) |
| GET | `/transacoes/sugestoes` | Sugestões de classificação para os lançamentos pendentes (`empresa_id`) |
| POST | `/transacoes/aplicar-sugestoes` | Aplica só as sugestões de alta confiança |
| POST | `/transacoes/classificar` | Classifica vários lançamentos de uma vez (`empresa_id`, `categoria_id`, `transacao_ids`) |
| POST | `/transacoes/importar` | Importa transações de um CSV para a empresa informada (`empresa_id`) |
| GET | `/transacoes/` | Lista transações da empresa (`empresa_id`; filtros: `data_inicio`, `data_fim`, `categoria_id`, `tipo`) |
| GET | `/transacoes/resumo` | Resumo do mês (parâmetros: `empresa_id`, `ano` e `mes`) |
| GET | `/transacoes/{id}` | Busca uma transação |
| PUT | `/transacoes/{id}` | Atualiza uma transação |
| DELETE | `/transacoes/{id}` | Exclui uma transação |
| PUT | `/metas/` | Cria ou atualiza a meta de uma categoria |
| GET | `/metas/` | Lista as metas da empresa (`empresa_id`) |
| GET | `/metas/status` | Gasto x meta no mês (parâmetros: `empresa_id`, `ano` e `mes`) |
| DELETE | `/metas/{id}` | Remove uma meta |
| GET | `/relatorios/evolucao` | Receitas e despesas por mês no ano (parâmetros: `empresa_id` e `ano`) |

## Estrutura do projeto

```
├── app/
│   ├── main.py          # criação da API e entrega do front-end
│   ├── database.py      # conexão com o banco
│   ├── models.py        # tabelas
│   ├── schemas.py       # validação dos dados
│   ├── crud.py          # operações no banco
│   ├── importacao.py    # leitura e validação do CSV
│   ├── seed.py          # dados de demonstração
│   └── routes/          # rotas da API
├── alembic/             # migrações do banco
├── alembic.ini
├── frontend/            # interface web (HTML, CSS e JS)
├── tests/               # testes automatizados
├── docs/                # imagens e CSV de exemplo
├── pytest.ini
├── requirements.txt
└── README.md
```

## Próximos passos

- DRE automática, com exportação para Excel e PDF
- Detectar transações duplicadas na importação
- Usar `Decimal` para valores monetários
- Banco PostgreSQL para guardar os dados online
- Login de usuários
- Editar e excluir categorias