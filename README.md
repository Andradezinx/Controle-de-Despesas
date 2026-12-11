# Controle de Despesas

API para controle de receitas e despesas pessoais, feita com Python e FastAPI.

## Funcionalidades

- Cadastro e listagem de categorias
- Cadastro, listagem, edição e exclusão de transações (receitas e despesas)
- Filtros de transações por período, categoria e tipo
- Resumo mensal com total de receitas, total de despesas, saldo e gastos por categoria
- Validação dos dados de entrada (por exemplo, valores negativos são recusados)
- Testes automatizados com banco de dados em memória
- Documentação interativa gerada automaticamente

## Tecnologias

- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pytest

## Como rodar

```bash
git clone https://github.com/Andradezinx/Controle-de-Despesas.git
cd Controle-de-Despesas
python -m venv venv
source venv/Scripts/activate   # no Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Acesse a documentação interativa em http://127.0.0.1:8000/docs

## Como rodar os testes

```bash
python -m pytest -v
```

## Endpoints principais

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/categorias/` | Cria uma categoria |
| GET | `/categorias/` | Lista as categorias |
| POST | `/transacoes/` | Cria uma transação |
| GET | `/transacoes/` | Lista transações (filtros: `data_inicio`, `data_fim`, `categoria_id`, `tipo`) |
| GET | `/transacoes/resumo` | Resumo do mês (parâmetros: `ano` e `mes`) |
| GET | `/transacoes/{id}` | Busca uma transação |
| PUT | `/transacoes/{id}` | Atualiza uma transação |
| DELETE | `/transacoes/{id}` | Exclui uma transação |

## Estrutura do projeto

```
├── app/
│   ├── main.py          # criação da API
│   ├── database.py      # conexão com o banco
│   ├── models.py        # tabelas
│   ├── schemas.py       # validação dos dados
│   ├── crud.py          # operações no banco
│   └── routes/          # rotas da API
├── tests/               # testes automatizados
├── pytest.ini
├── requirements.txt
└── README.md
```

## Próximos passos

- Interface web com formulário, tabela e cards de resumo
- Gráficos de gastos por categoria e evolução mensal
- Metas de gasto por categoria com alertas
- Importação de extrato em CSV
- Usar `Decimal` para valores monetários
- Login de usuários
- Deploy online