# API — Cadastro de Pacientes

Backend em Python (FastAPI + PostgreSQL) com autenticação JWT, permissões por
setor (enfermagem, farmácia, faturamento) e histórico de alterações gravado
no servidor.

## 1. Pré-requisitos

- Python 3.11+
- Um PostgreSQL rodando (local, Docker, ou um serviço gerenciado como
  Supabase/Railway/Neon)

## 2. Instalação

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Configuração

```bash
cp .env.example .env
```

Edite o `.env` e preencha:
- `DATABASE_URL` com os dados do seu Postgres
- `JWT_SECRET` com uma chave aleatória forte (sugestão de comando no próprio arquivo)
- `SEED_SENHA_ENFERMAGEM`, `SEED_SENHA_FARMACIA`, `SEED_SENHA_FATURAMENTO` com as
  senhas iniciais de cada setor

## 4. Criar as tabelas e os usuários de setor

```bash
python seed.py
```

Isso cria as tabelas (se ainda não existirem) e os três usuários de login:
`enfermagem`, `farmacia`, `faturamento` — com as senhas definidas no `.env`.

## 5. Rodar a API

```bash
uvicorn app.main:app --reload
```

A API sobe em `http://localhost:8000`. Documentação interativa automática em
`http://localhost:8000/docs`.

## 6. Testar rapidamente

```bash
# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"usuario":"enfermagem","senha":"SUA_SENHA_AQUI"}'

# Copie o access_token da resposta e use nas próximas chamadas:
curl http://localhost:8000/pacientes \
  -H "Authorization: Bearer SEU_TOKEN_AQUI"
```

## Estrutura do projeto

```
app/
  main.py            ponto de entrada, monta a aplicação e as rotas
  config.py           lê as variáveis de ambiente
  database.py          conexão com o Postgres
  models.py            tabelas: usuarios, pacientes, historico_pacientes
  schemas.py            formatos de entrada/saída da API (Pydantic)
  auth.py               hash de senha e criação/validação de JWT
  dependencies.py       usuário autenticado atual + checagem de permissão por setor
  services/historico.py cálculo do diff entre a ficha antiga e a nova
  routers/auth.py       POST /auth/login, POST /auth/refresh
  routers/pacientes.py  GET/POST/PUT /pacientes
seed.py                cria os três usuários de setor
```

## Regras de permissão (já aplicadas no backend, não só na interface)

| Ação                     | Enfermagem | Faturamento | Farmácia |
|--------------------------|:----------:|:-----------:|:--------:|
| Ver lista/ficha          | sim        | sim         | sim      |
| Criar nova ficha         | sim        | não         | não      |
| Editar ficha existente   | sim        | sim         | não      |

Cada tentativa de edição fora dessas regras é bloqueada com `403 Forbidden`
antes mesmo de tocar no banco — a farmácia nunca consegue gravar, mesmo que
alguém tente chamar a API diretamente sem passar pela interface.

## Próximos passos sugeridos

- Trocar `Base.metadata.create_all` por Alembic para migrações versionadas
  quando o schema começar a evoluir em produção
- Adicionar rate limiting no `/auth/login` (ex.: `slowapi`) para dificultar
  força bruta
- Servir a API atrás de HTTPS (obrigatório para dados de saúde)
- Conectar o protótipo HTML/JS anterior a esta API, trocando as chamadas de
  `window.storage` por `fetch()` para estes endpoints
