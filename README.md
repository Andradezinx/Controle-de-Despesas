# Controle de Despesas

API para controle de receitas e despesas pessoais, feita com Python e FastAPI.

## Funcionalidades
- Cadastro de categorias
- Cadastro, listagem, edição e exclusão de transações
- Documentação automática da API

## Tecnologias
- Python
- FastAPI
- SQLAlchemy
- SQLite

## Como rodar

    git clone https://github.com/Andradezinx/Controle-de-Despesas.git
    cd Controle-de-Despesas
    python -m venv venv
    source venv/Scripts/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Acesse a documentação em http://127.0.0.1:8000/docs

## Próximos passos
- Resumo mensal e filtros
- Testes automatizados
- Interface web com gráficos
- Usar Decimal para valores monetários