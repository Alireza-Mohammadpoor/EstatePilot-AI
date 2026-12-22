# Architecture

A **modular monolith**: one FastAPI application, one database, one Next.js app.

```mermaid
flowchart LR
  B[Browser] -->|httpOnly cookies| N[Next.js + API proxy]
  N -->|Bearer token| A[FastAPI]
  T[Telegram] -->|webhook or polling| A
  W[n8n] -->|X-N8N-Token| A
  A --> P[(PostgreSQL + PostGIS + pgvector)]
  A --> L[LLM / embedding providers]
```

## Backend layout (`backend/app`)
- `core/` configuration, enums, security, permissions
- `modules/<name>/` one business module: `models`, `schemas`, `router`
- `api/` auth dependencies, router registry, generic CRUD factory
- `integrations/` Telegram, n8n, LLM, embeddings, storage
- `agents/`, `rag/`, `workflows/`

## Decisions
- **Modules may import each other's models**, but external services are called only from `integrations/`.
- **Generic CRUD** covers simple resources. Move a module to its own router once it gains real business rules.
- **PostgreSQL is the source of truth** for prices and availability. Vector search is for documents only.
- **No arbitrary SQL for AI**: agents use an allow-list of validated tools.
- **Tokens never reach browser JavaScript**: the Next.js server holds them in httpOnly cookies and proxies calls.
- **RBAC**: `resource:action` permissions stored on roles. `read_all` controls whether a user sees other
  agents' records. Property listings are visible agency-wide, but editable only by the assigned agent or `read_all`.
- **Localization**: UI copy is in `frontend/src/lib/i18n/fa.ts`; some page-level strings are still inline and
  should be moved there before adding English.
