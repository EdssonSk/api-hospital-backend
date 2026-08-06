import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Setor(str, enum.Enum):
    enfermagem = "enfermagem"
    farmacia = "farmacia"
    faturamento = "faturamento"


class Acao(str, enum.Enum):
    criado = "criado"
    editado = "editado"


def gen_uuid():
    return str(uuid.uuid4())


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    nome = Column(String(120), nullable=False)
    usuario = Column(String(60), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    setor = Column(Enum(Setor), nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)


# Campos de dados clínicos que compõem uma ficha de paciente.
# Centralizado aqui para ser reaproveitado no cálculo de diff (ver services/historico.py).
CAMPOS_FICHA = [
    "dia",
    "hora",
    "nome",
    "data_nascimento",
    "convenio",
    "medico",
    "tipo_acesso",
    "protocolo",
    "ciclo",
    "autorizacao",
    "infusao",
    "justificativa",
    "data_estimada_atendimento", # ADICIONADO
    "medicamentos",              # ADICIONADO
]


class Paciente(Base):
    __tablename__ = "pacientes"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)

    dia = Column(String(20))
    hora = Column(String(10))
    nome = Column(String(200), nullable=False, index=True)
    data_nascimento = Column(String(20))
    convenio = Column(String(120))
    medico = Column(String(120))
    tipo_acesso = Column(String(120))
    protocolo = Column(String(120))
    ciclo = Column(String(60))
    autorizacao = Column(String(120))
    infusao = Column(String(120))
    justificativa = Column(Text)

    # --- NOVOS CAMPOS ADICIONADOS AQUI ---
    data_estimada_atendimento = Column(DateTime, nullable=True)
    medicamentos = Column(JSON, default=list)

    criado_por_id = Column(UUID(as_uuid=False), ForeignKey("usuarios.id"), nullable=False)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)
    atualizado_em = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Desnormalizado de propósito: evita um join extra só para mostrar
    # "quem modificou por último" na listagem. A fonte da verdade continua
    # sendo a tabela historico_pacientes.
    ultimo_setor = Column(Enum(Setor), nullable=True)
    atualizado_por_nome = Column(String(120), nullable=True)

    criado_por = relationship("Usuario")
    historico = relationship(
        "HistoricoPaciente",
        back_populates="paciente",
        order_by="desc(HistoricoPaciente.criado_em)",
        cascade="all, delete-orphan",
    )

    def to_dict_campos(self) -> dict:
        """Retorna somente os campos clínicos, usados para calcular o diff de alterações."""
        return {campo: getattr(self, campo) for campo in CAMPOS_FICHA}


class HistoricoPaciente(Base):
    __tablename__ = "historico_pacientes"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    paciente_id = Column(UUID(as_uuid=False), ForeignKey("pacientes.id"), nullable=False)
    usuario_id = Column(UUID(as_uuid=False), ForeignKey("usuarios.id"), nullable=False)
    setor = Column(Enum(Setor), nullable=False)
    acao = Column(Enum(Acao), nullable=False)
    # Lista de {"campo": ..., "valor_antigo": ..., "valor_novo": ...}
    alteracoes = Column(JSON, nullable=False, default=list)
    criado_em = Column(DateTime, default=datetime.utcnow, nullable=False)

    paciente = relationship("Paciente", back_populates="historico")
    usuario = relationship("Usuario")