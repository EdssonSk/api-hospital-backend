from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import exigir_setor, get_current_user
from app.models import Acao, HistoricoPaciente, Paciente, Usuario
from app.schemas import PacienteCreate, PacienteDetail, PacienteListItem, PacienteUpdate
from app.services.historico import calcular_diff

router = APIRouter(prefix="/pacientes", tags=["pacientes"])


@router.get("", response_model=list[PacienteListItem])
def listar_pacientes(
    busca: str | None = None,
    db: Session = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user),
):
    """Qualquer setor autenticado pode listar e visualizar pacientes."""
    query = db.query(Paciente)
    if busca:
        query = query.filter(or_(Paciente.nome.ilike(f"%{busca}%")))
    return query.order_by(Paciente.atualizado_em.desc()).all()


@router.get("/{paciente_id}", response_model=PacienteDetail)
def obter_paciente(
    paciente_id: str,
    db: Session = Depends(get_db),
    usuario_atual: Usuario = Depends(get_current_user),
):
    paciente = db.get(Paciente, paciente_id)
    if paciente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")
    return paciente


@router.post("", response_model=PacienteDetail, status_code=status.HTTP_201_CREATED)
def criar_paciente(
    dados: PacienteCreate,
    db: Session = Depends(get_db),
    usuario_atual: Usuario = Depends(exigir_setor("enfermagem")),
):
    """Só a enfermagem pode criar uma nova ficha."""
    paciente = Paciente(
        **dados.model_dump(),
        criado_por_id=usuario_atual.id,
        ultimo_setor=usuario_atual.setor,
        atualizado_por_nome=usuario_atual.nome,
    )
    db.add(paciente)
    db.flush()  # garante que paciente.id já existe antes de criar o histórico

    db.add(
        HistoricoPaciente(
            paciente_id=paciente.id,
            usuario_id=usuario_atual.id,
            setor=usuario_atual.setor,
            acao=Acao.criado,
            alteracoes=[],
        )
    )
    db.commit()
    db.refresh(paciente)
    return paciente


@router.put("/{paciente_id}", response_model=PacienteDetail)
def editar_paciente(
    paciente_id: str,
    dados: PacienteUpdate,
    db: Session = Depends(get_db),
    usuario_atual: Usuario = Depends(exigir_setor("enfermagem", "faturamento")),
):
    """Enfermagem e faturamento podem editar. Farmácia nunca chega aqui —
    barrada pelo exigir_setor acima antes de qualquer lógica rodar."""
    paciente = db.get(Paciente, paciente_id)
    if paciente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente não encontrado.")

    dados_antigos = paciente.to_dict_campos()
    dados_novos = dados.model_dump()

    alteracoes = calcular_diff(dados_antigos, dados_novos)

    for campo, valor in dados_novos.items():
        setattr(paciente, campo, valor)

    if alteracoes:
        paciente.atualizado_em = datetime.utcnow()
        paciente.ultimo_setor = usuario_atual.setor
        paciente.atualizado_por_nome = usuario_atual.nome
        db.add(
            HistoricoPaciente(
                paciente_id=paciente.id,
                usuario_id=usuario_atual.id,
                setor=usuario_atual.setor,
                acao=Acao.editado,
                alteracoes=alteracoes,
            )
        )

    db.commit()
    db.refresh(paciente)
    return paciente
