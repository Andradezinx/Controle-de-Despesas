from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas, sugestoes


CATEGORIA_PENDENTE = "A classificar"


# ---------- Empresas e contas ----------
def criar_empresa(db: Session, dados: schemas.EmpresaCreate) -> models.Empresa:
    empresa = models.Empresa(**dados.model_dump())
    db.add(empresa)
    db.commit()
    db.refresh(empresa)
    return empresa


def listar_empresas(db: Session) -> list[models.Empresa]:
    return list(db.scalars(select(models.Empresa).order_by(models.Empresa.nome)))


def obter_empresa(db: Session, empresa_id: int) -> models.Empresa | None:
    return db.get(models.Empresa, empresa_id)


def obter_empresa_por_nome(db: Session, nome: str) -> models.Empresa | None:
    return db.scalar(select(models.Empresa).where(models.Empresa.nome == nome))


def criar_conta(db: Session, empresa_id: int, dados: schemas.ContaCreate) -> models.Conta:
    conta = models.Conta(empresa_id=empresa_id, **dados.model_dump())
    db.add(conta)
    db.commit()
    db.refresh(conta)
    return conta


def listar_contas(db: Session, empresa_id: int) -> list[models.Conta]:
    return list(
        db.scalars(
            select(models.Conta)
            .where(models.Conta.empresa_id == empresa_id)
            .order_by(models.Conta.nome)
        )
    )


def obter_conta(db: Session, conta_id: int) -> models.Conta | None:
    return db.get(models.Conta, conta_id)


def obter_conta_por_nome(db: Session, empresa_id: int, nome: str) -> models.Conta | None:
    return db.scalar(
        select(models.Conta).where(
            models.Conta.empresa_id == empresa_id, models.Conta.nome == nome
        )
    )


# ---------- Categorias ----------
def criar_categoria(db: Session, dados: schemas.CategoriaCreate) -> models.Categoria:
    categoria = models.Categoria(**dados.model_dump())
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


def listar_categorias(db: Session) -> list[models.Categoria]:
    return list(db.scalars(select(models.Categoria).order_by(models.Categoria.nome)))


def obter_categoria(db: Session, categoria_id: int) -> models.Categoria | None:
    return db.get(models.Categoria, categoria_id)


def criar_categoria_com_codigo(
    db: Session, nome: str, codigo: str, grupo_dre: str | None
) -> models.Categoria:
    categoria = models.Categoria(nome=nome, codigo=codigo, grupo_dre=grupo_dre)
    db.add(categoria)
    return categoria


def obter_categoria_por_codigo(db: Session, codigo: str) -> models.Categoria | None:
    return db.scalar(select(models.Categoria).where(models.Categoria.codigo == codigo))


def obter_ou_criar_categoria(db: Session, nome: str) -> models.Categoria:
    categoria = obter_categoria_por_nome(db, nome)
    if categoria is None:
        categoria = models.Categoria(nome=nome)
        db.add(categoria)
        db.flush()
    return categoria


def fitids_existentes(db: Session, conta_id: int, fitids: list[str]) -> set[str]:
    """Quais desses códigos de extrato já foram importados para a conta."""
    achados: set[str] = set()
    for inicio in range(0, len(fitids), 500):  # SQLite limita as variáveis por consulta
        parte = fitids[inicio : inicio + 500]
        achados.update(
            db.scalars(
                select(models.Transacao.fitid).where(
                    models.Transacao.conta_id == conta_id,
                    models.Transacao.fitid.in_(parte),
                )
            )
        )
    return achados


def obter_categoria_por_nome(db: Session, nome: str) -> models.Categoria | None:
    return db.scalar(select(models.Categoria).where(models.Categoria.nome == nome))


# ---------- Transações ----------
def criar_transacao(db: Session, dados: schemas.TransacaoCreate) -> models.Transacao:
    transacao = models.Transacao(**dados.model_dump())
    db.add(transacao)
    db.commit()
    db.refresh(transacao)
    return transacao


def listar_transacoes(
    db: Session,
    empresa_id: int,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    categoria_id: int | None = None,
    tipo: str | None = None,
) -> list[models.Transacao]:
    consulta = select(models.Transacao).where(models.Transacao.empresa_id == empresa_id)
    if data_inicio:
        consulta = consulta.where(models.Transacao.data >= data_inicio)
    if data_fim:
        consulta = consulta.where(models.Transacao.data <= data_fim)
    if categoria_id:
        consulta = consulta.where(models.Transacao.categoria_id == categoria_id)
    if tipo:
        consulta = consulta.where(models.Transacao.tipo == tipo)
    return list(db.scalars(consulta.order_by(models.Transacao.data.desc())))


def exemplos_classificados(db: Session, empresa_id: int) -> list["sugestoes.Exemplo"]:
    """O histórico da empresa: tudo o que já tem classificação de verdade."""
    consulta = select(models.Transacao).where(models.Transacao.empresa_id == empresa_id)
    pendente = obter_categoria_por_nome(db, CATEGORIA_PENDENTE)
    if pendente is not None:
        consulta = consulta.where(models.Transacao.categoria_id != pendente.id)
    return [
        sugestoes.Exemplo(
            tipo=t.tipo,
            texto=sugestoes.montar_texto(t.fornecedor, t.historico, t.descricao),
            categoria_id=t.categoria_id,
        )
        for t in db.scalars(consulta)
    ]


def listar_pendentes(db: Session, empresa_id: int) -> list[models.Transacao]:
    """Lançamentos da empresa que ainda estão em "A classificar", de todos os meses."""
    pendente = obter_categoria_por_nome(db, CATEGORIA_PENDENTE)
    if pendente is None:
        return []
    return list(
        db.scalars(
            select(models.Transacao)
            .where(
                models.Transacao.empresa_id == empresa_id,
                models.Transacao.categoria_id == pendente.id,
            )
            .order_by(models.Transacao.data, models.Transacao.id)
        )
    )


def classificar_em_lote(
    db: Session, empresa_id: int, transacao_ids: list[int], categoria_id: int
) -> int:
    """Troca a categoria de várias transações. Só mexe nas que são da empresa informada."""
    atualizadas = 0
    ids = list(dict.fromkeys(transacao_ids))
    for inicio in range(0, len(ids), 500):  # SQLite limita as variáveis por consulta
        parte = ids[inicio : inicio + 500]
        transacoes = db.scalars(
            select(models.Transacao).where(
                models.Transacao.empresa_id == empresa_id,
                models.Transacao.id.in_(parte),
            )
        )
        for transacao in transacoes:
            transacao.categoria_id = categoria_id
            atualizadas += 1
    db.commit()
    return atualizadas


def obter_transacao(db: Session, transacao_id: int) -> models.Transacao | None:
    return db.get(models.Transacao, transacao_id)


def atualizar_transacao(
    db: Session, transacao: models.Transacao, dados: schemas.TransacaoCreate
) -> models.Transacao:
    for campo, valor in dados.model_dump().items():
        setattr(transacao, campo, valor)
    db.commit()
    db.refresh(transacao)
    return transacao


def excluir_transacao(db: Session, transacao: models.Transacao) -> None:
    db.delete(transacao)
    db.commit()

def resumo_mensal(db: Session, empresa_id: int, ano: int, mes: int) -> dict:
    inicio = date(ano, mes, 1)
    fim = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)

    totais = db.execute(
        select(models.Transacao.tipo, func.sum(models.Transacao.valor))
        .where(
            models.Transacao.empresa_id == empresa_id,
            models.Transacao.data >= inicio,
            models.Transacao.data < fim,
        )
        .group_by(models.Transacao.tipo)
    ).all()
    por_tipo = {tipo: total for tipo, total in totais}
    receitas = por_tipo.get("receita", 0.0)
    despesas = por_tipo.get("despesa", 0.0)

    por_categoria = db.execute(
        select(models.Categoria.nome, func.sum(models.Transacao.valor))
        .join(models.Transacao)
        .where(
            models.Transacao.empresa_id == empresa_id,
            models.Transacao.tipo == "despesa",
            models.Transacao.data >= inicio,
            models.Transacao.data < fim,
        )
        .group_by(models.Categoria.nome)
    ).all()

    return {
        "ano": ano,
        "mes": mes,
        "total_receitas": receitas,
        "total_despesas": despesas,
        "saldo": receitas - despesas,
        "despesas_por_categoria": [
            {"categoria": nome, "total": total} for nome, total in por_categoria
        ],
    }

# ---------- Metas ----------
def salvar_meta(db: Session, dados: schemas.MetaCreate) -> models.Meta:
    meta = db.scalar(
        select(models.Meta).where(
            models.Meta.empresa_id == dados.empresa_id,
            models.Meta.categoria_id == dados.categoria_id,
        )
    )
    if meta:
        meta.valor = dados.valor
    else:
        meta = models.Meta(**dados.model_dump())
        db.add(meta)
    db.commit()
    db.refresh(meta)
    return meta


def listar_metas(db: Session, empresa_id: int) -> list[models.Meta]:
    return list(db.scalars(select(models.Meta).where(models.Meta.empresa_id == empresa_id)))


def obter_meta(db: Session, meta_id: int) -> models.Meta | None:
    return db.get(models.Meta, meta_id)


def excluir_meta(db: Session, meta: models.Meta) -> None:
    db.delete(meta)
    db.commit()


def status_metas(db: Session, empresa_id: int, ano: int, mes: int) -> list[dict]:
    inicio = date(ano, mes, 1)
    fim = date(ano + 1, 1, 1) if mes == 12 else date(ano, mes + 1, 1)

    gastos = dict(
        db.execute(
            select(models.Transacao.categoria_id, func.sum(models.Transacao.valor))
            .where(
                models.Transacao.empresa_id == empresa_id,
                models.Transacao.tipo == "despesa",
                models.Transacao.data >= inicio,
                models.Transacao.data < fim,
            )
            .group_by(models.Transacao.categoria_id)
        ).all()
    )

    metas = db.execute(
        select(models.Meta, models.Categoria.nome)
        .join(models.Categoria, models.Categoria.id == models.Meta.categoria_id)
        .where(models.Meta.empresa_id == empresa_id)
    ).all()

    resultado = []
    for meta, nome in metas:
        gasto = gastos.get(meta.categoria_id, 0.0)
        resultado.append(
            {
                "meta_id": meta.id,
                "categoria_id": meta.categoria_id,
                "categoria": nome,
                "meta": meta.valor,
                "gasto": gasto,
                "percentual": round(gasto / meta.valor * 100, 1),
                "estourou": gasto > meta.valor,
            }
        )
    return resultado


# ---------- Relatórios ----------
def evolucao_anual(db: Session, empresa_id: int, ano: int) -> list[dict]:
    transacoes = db.execute(
        select(models.Transacao.data, models.Transacao.tipo, models.Transacao.valor).where(
            models.Transacao.empresa_id == empresa_id,
            models.Transacao.data >= date(ano, 1, 1),
            models.Transacao.data < date(ano + 1, 1, 1),
        )
    ).all()

    meses = {
        m: {"ano": ano, "mes": m, "receitas": 0.0, "despesas": 0.0} for m in range(1, 13)
    }
    for data, tipo, valor in transacoes:
        chave = "receitas" if tipo == "receita" else "despesas"
        meses[data.month][chave] += valor
    return list(meses.values())