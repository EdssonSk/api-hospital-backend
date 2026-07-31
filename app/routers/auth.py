from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel
from passlib.context import CryptContext # <-- Importamos a biblioteca de criptografia direto aqui

from app.auth import criar_access_token, criar_refresh_token, decodificar_token, verify_password
from app.database import get_db
from app.models import Usuario
from app.schemas import AccessTokenResponse, LoginRequest, RefreshRequest, TokenResponse

# Criamos o "motor" de criptografia para a nova senha
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

router = APIRouter(prefix="/auth", tags=["autenticação"])
security = HTTPBearer()

@router.post("/login", response_model=TokenResponse)
def login(dados: LoginRequest, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.usuario == dados.usuario).first()

    erro_login = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Usuário ou senha inválidos.",
    )

    if usuario is None or not usuario.ativo:
        raise erro_login
    if not verify_password(dados.senha, usuario.senha_hash):
        raise erro_login

    return TokenResponse(
        access_token=criar_access_token(usuario.id, usuario.setor.value),
        refresh_token=criar_refresh_token(usuario.id),
        setor=usuario.setor,
        nome=usuario.nome,
    )


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh(dados: RefreshRequest, db: Session = Depends(get_db)):
    payload = decodificar_token(dados.refresh_token)
    erro_refresh = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Refresh token inválido ou expirado. Faça login novamente.",
    )
    if payload is None or payload.get("type") != "refresh":
        raise erro_refresh

    usuario = db.get(Usuario, payload.get("sub"))
    if usuario is None or not usuario.ativo:
        raise erro_refresh

    return AccessTokenResponse(access_token=criar_access_token(usuario.id, usuario.setor.value))


# =========================================================
# ROTAS NOVAS DE MUDANÇA DE SENHA
# =========================================================

class MudarSenhaRequest(BaseModel):
    senha_atual: str
    nova_senha: str

@router.post("/mudar-senha")
def mudar_senha(
    dados: MudarSenhaRequest,
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # 1. Descobrimos quem é o usuário logado lendo o Token
    payload = decodificar_token(credentials.credentials)
    erro_auth = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sessão inválida ou expirada. Faça login novamente."
    )
    
    if payload is None or payload.get("type") != "access":
        raise erro_auth

    usuario_atual = db.get(Usuario, payload.get("sub"))
    if usuario_atual is None or not usuario_atual.ativo:
        raise erro_auth

    # 2. Verifica se a senha antiga digitada está correta
    if not verify_password(dados.senha_atual, usuario_atual.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A senha atual está incorreta."
        )
    
    # 3. Previne o bug de limite de bytes do bcrypt
    if len(dados.nova_senha) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A nova senha é muito longa."
        )

    # 4. Usa o motor que criamos lá em cima para criptografar e salvar
    usuario_atual.senha_hash = pwd_context.hash(dados.nova_senha)
    db.commit()
    
    return {"detail": "Senha alterada com sucesso."}
# =========================================================
# ROTA PARA CADASTRAR NOVOS USUÁRIOS
# =========================================================

# Defina aqui as senhas de autorização específicas para cada setor:
SENHAS_AUTORIZACAO_SETOR = {
    "enfermagem": "1234",
    "farmacia": "12345",
    "faturamento": "123456"
}

class RegistroRequest(BaseModel):
    nome: str
    usuario: str
    senha: str
    setor: str
    senha_autorizacao: str  # Campo obrigatório

@router.post("/registrar")
def registrar(dados: RegistroRequest, db: Session = Depends(get_db)):
    # 1. Trava de Segurança Específica por Setor
    senha_correta = SENHAS_AUTORIZACAO_SETOR.get(dados.setor)
    
    if not senha_correta or dados.senha_autorizacao != senha_correta:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Senha de autorização inválida para o setor selecionado."
        )

    # 2. Verifica se o nome de usuário (login) já existe no sistema
    usuario_existente = db.query(Usuario).filter(Usuario.usuario == dados.usuario).first()
    if usuario_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Este nome de usuário já está em uso. Tente outro."
        )
    
    # 3. Criptografa a senha e cria o novo usuário no banco
    novo_usuario = Usuario(
        nome=dados.nome,
        usuario=dados.usuario,
        senha_hash=pwd_context.hash(dados.senha),
        setor=dados.setor
    )
    db.add(novo_usuario)
    db.commit()
    
    return {"detail": "Usuário cadastrado com sucesso!"}