from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(senha_pura: str) -> str:
    return pwd_context.hash(senha_pura)


def verify_password(senha_pura: str, senha_hash: str) -> bool:
    return pwd_context.verify(senha_pura, senha_hash)


def _criar_token(dados: dict, expira_em: timedelta) -> str:
    payload = dados.copy()
    payload["exp"] = datetime.now(timezone.utc) + expira_em
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def criar_access_token(usuario_id: str, setor: str) -> str:
    return _criar_token(
        {"sub": usuario_id, "setor": setor, "type": "access"},
        timedelta(minutes=settings.access_token_expire_minutes),
    )


def criar_refresh_token(usuario_id: str) -> str:
    return _criar_token(
        {"sub": usuario_id, "type": "refresh"},
        timedelta(days=settings.refresh_token_expire_days),
    )


def decodificar_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError:
        return None
