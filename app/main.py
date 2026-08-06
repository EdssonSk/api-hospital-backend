from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import auth, pacientes

app = FastAPI(title="API - Cadastro de Pacientes")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Modificado temporariamente para testar a integração com o HTML
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(pacientes.router)


@app.on_event("startup")
def criar_tabelas():
    # Em produção real prefira Alembic para migrações versionadas.
    # create_all() é suficiente para subir o projeto rapidamente em desenvolvimento.
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check():
    return {"status": "ok"}