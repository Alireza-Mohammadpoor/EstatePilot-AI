# EstatePilot AI

**An AI-powered real estate operations platform for a single real estate agency.**

EstatePilot AI combines property management, customer relationship management (CRM), property matching, and AI-assisted workflows in a Persian-first, RTL interface.

> **Project status:** Active development. Backend automated tests and frontend validation have passed. External integrations still require end-to-end verification.

## Overview

EstatePilot AI is designed for one real estate office, not as a multi-tenant SaaS platform.

The goal is to help the agency manage its properties, customer relationships, requirements, and daily operations through a unified platform with AI-assisted capabilities.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 15, React, TypeScript |
| UI | Tailwind CSS, RTL / Persian localization |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy 2 |
| Migrations | Alembic |
| Geospatial data | PostGIS |
| Vector search | pgvector |
| AI architecture | LangGraph, custom Agent Core |
| Messaging | Telegram Bot API, aiogram |
| Automation | n8n |
| Infrastructure | Docker Compose |

## Core Capabilities

### Property Management
- Property records and structured property information.
- Sale and rental workflows.
- Property matching based on customer requirements.
- Database-backed property search.

### CRM
- Customer records and relationship management.
- Customer requirements and property preferences.
- Ownership-aware CRM access controls.
- Customer profiles and dashboard views.

### AI-Assisted Operations
- LLM integration through an OpenAI-compatible provider.
- Agent-oriented architecture.
- Retrieval-Augmented Generation (RAG) foundations.
- Property search using structured database queries.
- AI-assisted customer conversations.

### Telegram Integration
- Telegram bot integration using aiogram.
- Customer and staff interaction workflows.
- Conversation handling and update deduplication.
- Staff escalation and response workflows.

### Automation Architecture
- n8n integration through an optional Docker Compose profile.
- Agent Core package for reusable agent execution, tools, guardrails, and reliability mechanisms.

## Architecture

```text
                 Next.js Frontend
                        |
                        v
                   FastAPI API
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
         CRM        Properties      Assistant
          |             |             |
          +-------------+-------------+
                        |
                        v
                   PostgreSQL
                 /      |       \
             PostGIS  pgvector  Alembic

       Telegram Bot <--> Assistant
                           |
                           v
                      LLM Provider

                  n8n Automation
```

See `docs/architecture/overview.md` and `docs/ai/agents-and-rag.md` for further details.

## Project Structure

```text
estatepilot-ai/
├── backend/
│   ├── app/
│   │   ├── integrations/
│   │   ├── modules/
│   │   ├── rag/
│   │   └── ...
│   ├── migrations/
│   ├── packages/
│   │   └── agent-core/
│   ├── scripts/
│   └── tests/
├── frontend/
│   └── src/
├── docs/
├── docker-compose.yml
└── README.md
```

## Getting Started

### Requirements

- Docker Desktop with the WSL 2 backend.
- Git.
- Internet access for downloading dependencies and container images.

### 1. Clone the repository

```bash
git clone <REPOSITORY_URL>
cd estatepilot-ai
```

### 2. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Edit `.env` and configure the required database credentials, application secrets, and administrator credentials.

For AI and Telegram features, configure the corresponding provider and bot settings.

**Never commit your actual `.env` file or API credentials.**

### 3. Start the application

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Wait for the required services to start.

If the backend is not running, inspect its logs:

```bash
docker compose logs --tail=100 backend
```

### 4. Initialize the database and administrator

Database migrations run automatically when the backend container starts.

After the backend is running, create the default roles and the first administrator:

```bash
docker compose exec backend python -m scripts.seed
```

Before running this command, configure both `FIRST_ADMIN_EMAIL` and `FIRST_ADMIN_PASSWORD` in `.env`.

The seed script is idempotent: it creates default roles and creates the first administrator only when the required credentials are configured and no user already exists.

### 5. Access the application

- Frontend: `http://localhost:3000`
- Backend API documentation: `http://localhost:8000/docs`
- Backend health endpoint: `http://localhost:8000/health`

## Optional Services

### Telegram Bot

Configure `TELEGRAM_BOT_TOKEN` and the required assistant settings, then start:

```bash
docker compose --profile telegram-polling up -d --build
```

### n8n

```bash
docker compose --profile automation up -d
```

Access n8n at `http://localhost:5678`.

## Testing and Validation

The following validation results have been recorded during development:

| Check | Result |
|---|---|
| Backend automated tests | 256 passed |
| Frontend TypeScript typecheck | Passed |
| Frontend lint | Passed |
| Frontend production build | Passed |
| Docker Compose configuration | Passed |

The backend test run reported three Starlette deprecation warnings.

These results describe automated validation. They do not, by themselves, establish production readiness or successful end-to-end operation of external services.

## Documentation

Additional technical documentation:

- `docs/architecture/overview.md`
- `docs/ai/agents-and-rag.md`
- `docs/api/endpoints.md`
- `docs/database/schema.md`
- `docs/integrations/telegram.md`
- `docs/integrations/n8n.md`
- `docs/security/crm-authorization.md`
- `docs/development/setup.md`

## Security

- Environment-specific secrets must remain outside version control.
- CRM authorization and ownership rules are enforced by the backend.
- Database access should use parameterized queries.
- Production deployments require environment-specific security configuration and operational review.

## Development Status

EstatePilot AI is under active development. Its architecture and implementation are evolving as the CRM, AI assistant, property search, and integrations are brought together.

External LLM availability, Telegram connectivity, and complete end-to-end workflows should be verified in the target deployment environment before production use.

## License

License information will be added when the repository's distribution terms are finalized.