"""Cria os três usuários de setor (enfermagem, farmácia, faturamento).

Rode uma vez após configurar o banco:
    python seed.py
"""

from app.auth import hash_password
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Setor, Usuario

USUARIOS_INICIAIS = [
    {"nome": "Enfermagem", "usuario": "enfermagem", "setor": Setor.enfermagem, "senha": settings.seed_senha_enfermagem},
    {"nome": "Farmácia", "usuario": "farmacia", "setor": Setor.farmacia, "senha": settings.seed_senha_farmacia},
    {"nome": "Faturamento", "usuario": "faturamento", "setor": Setor.faturamento, "senha": settings.seed_senha_faturamento},
]


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        for dados in USUARIOS_INICIAIS:
            if not dados["senha"]:
                print(f"Pulei '{dados['usuario']}': defina a senha no .env antes de rodar o seed.")
                continue

            existente = db.query(Usuario).filter(Usuario.usuario == dados["usuario"]).first()
            if existente:
                print(f"Usuário '{dados['usuario']}' já existe — pulando.")
                continue

            usuario = Usuario(
                nome=dados["nome"],
                usuario=dados["usuario"],
                setor=dados["setor"],
                senha_hash=hash_password(dados["senha"]),
            )
            db.add(usuario)
            print(f"Usuário '{dados['usuario']}' criado para o setor {dados['setor'].value}.")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
