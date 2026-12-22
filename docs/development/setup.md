# Development

Requirements: Python 3.12, Node 22, PostgreSQL 16 with PostGIS and pgvector (UTF8 encoding).

## Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt -c constraints.txt   # on Windows activate with: .venv\Scripts\Activate.ps1
cp .env.example .env          # set SECRET_KEY and DATABASE_URL
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

## Frontend
```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

## Checks
```bash
cd backend && ruff check . && pytest
TEST_DATABASE_URL=postgresql+asyncpg://USER:PASS@localhost:5432/estatepilot_test pytest
cd frontend && npm run typecheck && npm run lint && npm run build
```
Integration tests **drop every table** in `TEST_DATABASE_URL`; the database name must contain `test`.
