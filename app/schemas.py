from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import Acao, Setor

# ---------- Novo Molde para os Medicamentos ----------
class MedicamentoItem(BaseModel):
    nome: str
    dose: str


# ---------- Autenticação ----------

class LoginRequest(BaseModel):
    usuario: str
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    setor: Setor
    nome: str


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Pacientes ----------

class PacienteBase(BaseModel):
    dia: Optional[str] = None
    hora: Optional[str] = None
    nome: str
    data_nascimento: Optional[str] = None
    convenio: Optional[str] = None
    medico: Optional[str] = None
    tipo_acesso: Optional[str] = None
    protocolo: Optional[str] = None
    ciclo: Optional[str] = None
    autorizacao: Optional[str] = None
    infusao: Optional[str] = None
    justificativa: Optional[str] = None
    
    # --- NOVOS CAMPOS ADICIONADOS AQUI ---
    data_estimada_atendimento: Optional[datetime] = None
    medicamentos: Optional[list[MedicamentoItem]] = []
    # (Note que os campos antigos "medicamento" e "dose_realizada" foram removidos)


class PacienteCreate(PacienteBase):
    pass


class PacienteUpdate(PacienteBase):
    pass


class UsuarioResumo(BaseModel):
    id: str
    nome: str
    setor: Setor

    model_config = ConfigDict(from_attributes=True)


class PacienteListItem(PacienteBase):
    id: str
    atualizado_em: datetime
    ultimo_setor: Optional[Setor] = None
    atualizado_por_nome: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AlteracaoCampo(BaseModel):
    campo: str
    valor_antigo: Optional[str] = None
    valor_novo: Optional[str] = None


class HistoricoItem(BaseModel):
    id: str
    setor: Setor
    acao: Acao
    alteracoes: list[AlteracaoCampo]
    criado_em: datetime
    usuario: UsuarioResumo

    model_config = ConfigDict(from_attributes=True)


class PacienteDetail(PacienteBase):
    id: str
    criado_em: datetime
    atualizado_em: datetime
    ultimo_setor: Optional[Setor] = None
    atualizado_por_nome: Optional[str] = None
    historico: list[HistoricoItem]

    model_config = ConfigDict(from_attributes=True)