# EstatePilot AI

Internal real estate management and AI-assisted operations platform for **one** agency in Iran (sale and rental).
Not multi-tenant. Persian-first, RTL.

**Stack:** Next.js 15, TypeScript, Tailwind | FastAPI, SQLAlchemy 2, Alembic | PostgreSQL 16 + PostGIS + pgvector |
LangGraph | aiogram | n8n

This is a **foundation**, not a finished product. Read `IMPLEMENTATION_STATUS.md` first.

## Windows 10/11 setup (PowerShell + Docker Desktop)

### 1. Requirements
- Docker Desktop, running, with **Linux containers** (the WSL 2 engine).
- An x86-64 PC (the PostGIS image is built for amd64 only).
- Internet access to Docker Hub, apt.postgresql.org, PyPI and npm for the first build. From Iran this may
  need a mirror or VPN.

```powershell
docker version
docker compose version
```

Run all commands below from the project folder (the one with `docker-compose.yml`).

### 2. Configure `.env`
If you do not have one yet: `Copy-Item .env.example .env`. Edit it with `notepad .env` and keep it UTF-8.

| Variable | Rule |
|---|---|
| `POSTGRES_PASSWORD` | required; letters, digits and `. _ ~ -` only |
| `SECRET_KEY` | required; 32+ characters |
| `FIRST_ADMIN_EMAIL` | your login; not a `.local`, `.test` or `localhost` address |
| `FIRST_ADMIN_PASSWORD` | 10+ characters, at most 72 bytes; avoid `$` |

Generate a random value (run once per secret and paste the result into `.env`):

```powershell
$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
-join ($bytes | ForEach-Object { $_.ToString('x2') })
```

Check the file (values are never printed):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check-env.ps1
```

### 3. Build and start
```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
```
Wait until `db`, `backend` and `frontend` show **healthy**. Database migrations run automatically when the
backend starts.

### 4. Create roles and the first administrator
```powershell
docker compose exec backend python -m scripts.seed
```
If you edit `.env` later, run `docker compose up -d` again so containers receive the new values.

### 5. Open
- App: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: `Invoke-RestMethod http://localhost:8000/health`

The web UI has no create/edit forms yet. To add records, open the API docs, call `POST /api/v1/auth/login`,
then press **Authorize** and paste the `access_token`.

Ports are published on `127.0.0.1` only, so other computers on your network cannot connect. This setup runs
development servers and is not meant to be shared.

## Optional services

```powershell
# Telegram long polling: set TELEGRAM_BOT_TOKEN first. No public URL or webhook needed.
docker compose --profile telegram-polling up -d --build
docker compose --profile telegram-polling logs -f telegram-polling

# n8n at http://localhost:5678 (inside workflows the API is http://backend:8000)
docker compose --profile automation up -d
```

## Everyday commands

```powershell
docker compose logs -f backend                 # Ctrl+C stops following
docker compose restart backend
docker compose up -d --build -V                # after changing requirements or package.json
docker compose --profile telegram-polling --profile automation down   # stop; data is kept
docker volume prune                            # remove unused anonymous volumes left by "down"
docker compose down -v                         # DELETES the database, media and n8n data
```

`docker volume prune` affects unused anonymous volumes of **all** your Docker projects.

### Backup
Do not redirect a dump with `>` in PowerShell; it corrupts binary files. Use (with your user and database names):

```powershell
docker compose exec db pg_dump -U estatepilot -Fc -f /tmp/estatepilot.dump estatepilot
docker compose cp db:/tmp/estatepilot.dump .\estatepilot.dump
```

### Tests inside Docker
```powershell
docker compose exec db sh -c 'createdb -U $POSTGRES_USER ${POSTGRES_DB}_test'
docker compose exec backend sh -c 'pip install -q -r requirements-dev.txt -c constraints.txt && TEST_DATABASE_URL=${DATABASE_URL}_test python -m pytest -q'
```
Integration tests **erase** the test database.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `port is already allocated` / access forbidden | Change `DB_PORT`, `BACKEND_PORT`, `FRONTEND_PORT` or `N8N_PORT` in `.env` |
| `password authentication failed` | The database volume was created with other credentials. Restore them, or `docker compose down -v` (deletes data) |
| Database build fails at `apt-get update` | Check network access; see `docs/development/infrastructure-audit.md` |
| Polling exits with `Set TELEGRAM_BOT_TOKEN first` | Add the token to `.env`, then start the profile again |
| Polling logs a network error | `api.telegram.org` is unreachable from your network |
| Login fails after seeding | Check the email rules above and re-run the seed |

## More documentation
`docs/development/setup.md` (without Docker), `docs/development/infrastructure-audit.md`,
`docs/architecture/overview.md`, `docs/integrations/`, `PROJECT_MANIFEST.md`.
