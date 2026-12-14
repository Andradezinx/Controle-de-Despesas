from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, models, ofx, schemas
from ..database import get_db

router = APIRouter(prefix="/ofx", tags=["Importação OFX"])

CATEGORIA_PENDENTE = crud.CATEGORIA_PENDENTE


def _ler(db: Session, dados: schemas.OfxEntrada) -> tuple[ofx.ExtratoOfx, set[str]]:
    """Valida empresa e conta, lê o arquivo e descobre o que já foi importado."""
    if not crud.obter_empresa(db, dados.empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    conta = crud.obter_conta(db, dados.conta_id)
    if not conta:
        raise HTTPException(status_code=404, detail="Conta não encontrada")
    if conta.empresa_id != dados.empresa_id:
        raise HTTPException(status_code=400, detail="A conta não pertence a essa empresa")
    try:
        extrato = ofx.ler_extrato(dados.conteudo)
    except ofx.OfxInvalido as erro:
        raise HTTPException(status_code=400, detail=str(erro))
    existentes = crud.fitids_existentes(db, dados.conta_id, [l.fitid for l in extrato.lancamentos])
    return extrato, existentes


def _tipo(valor) -> str:
    return "receita" if valor > 0 else "despesa"


@router.post("/previa", response_model=schemas.OfxPreviaOut)
def previa(dados: schemas.OfxEntrada, db: Session = Depends(get_db)):
    extrato, existentes = _ler(db, dados)
    itens = [
        schemas.OfxLancamentoOut(
            fitid=l.fitid,
            data=l.data,
            valor=float(abs(l.valor)),
            tipo=_tipo(l.valor),
            descricao=l.descricao,
            historico=l.historico,
            duplicado=l.fitid in existentes,
        )
        for l in extrato.lancamentos
    ]
    return schemas.OfxPreviaOut(
        banco_id=extrato.banco_id,
        conta_no_arquivo=extrato.conta_id,
        periodo_inicio=extrato.inicio,
        periodo_fim=extrato.fim,
        saldo_final=float(extrato.saldo_final) if extrato.saldo_final is not None else None,
        data_saldo=extrato.data_saldo,
        total_creditos=round(sum(i.valor for i in itens if i.tipo == "receita"), 2),
        total_debitos=round(sum(i.valor for i in itens if i.tipo == "despesa"), 2),
        novos=sum(1 for i in itens if not i.duplicado),
        duplicados=sum(1 for i in itens if i.duplicado),
        avisos=extrato.avisos,
        lancamentos=itens,
    )


@router.post("/importar", response_model=schemas.OfxImportacaoOut)
def importar(dados: schemas.OfxEntrada, db: Session = Depends(get_db)):
    extrato, existentes = _ler(db, dados)
    novos = [l for l in extrato.lancamentos if l.fitid not in existentes]

    if novos:
        pendente = crud.obter_ou_criar_categoria(db, CATEGORIA_PENDENTE)
        db.add_all(
            models.Transacao(
                descricao=l.descricao[:200],
                valor=float(abs(l.valor)),
                data=l.data,
                tipo=_tipo(l.valor),
                categoria_id=pendente.id,
                empresa_id=dados.empresa_id,
                conta_id=dados.conta_id,
                historico=l.historico[:100] if l.historico else None,
                fitid=l.fitid,
            )
            for l in novos
        )
    db.commit()
    return schemas.OfxImportacaoOut(
        importadas=len(novos),
        duplicadas=len(extrato.lancamentos) - len(novos),
        avisos=extrato.avisos,
    )
