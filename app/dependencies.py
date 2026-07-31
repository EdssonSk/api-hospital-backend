from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth import decodificar_token
from app.database import get_db
from app.models import Usuario

# tokenUrl é só para documentação automática (Swagger); o login real é /auth/login
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sessão inválida ou expirada. Faça login novamente.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decodificar_token(token)
    if payload is None or payload.get("type") != "access":
        raise credenciais_invalidas

    usuario_id = payload.get("sub")
    if usuario_id is None:
        raise credenciais_invalidas

    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise credenciais_invalidas

    return usuario


def exigir_setor(*setores_permitidos: str):
    """Dependency factory: bloqueia a rota para qualquer setor fora da lista.

    Uso: Depends(exigir_setor("enfermagem", "faturamento"))
    """

    def checagem(usuario_atual: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario_atual.setor.value not in setores_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"O setor '{usuario_atual.setor.value}' não tem permissão para esta ação.",
            )
        return usuario_atual

    return checagem
