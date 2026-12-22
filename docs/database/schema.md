# Database

Models live in `backend/app/modules/*/models.py`; the initial migration is
`backend/migrations/versions/0001_initial_schema.py`.

```mermaid
erDiagram
  users }o--o{ roles : user_roles
  users ||--o{ properties : assigned_agent
  clients ||--o{ properties : owns
  properties ||--o{ property_media : has
  properties ||--o{ property_features : has
  clients ||--o{ client_requirements : wants
  clients ||--o{ leads : generates
  clients ||--o{ activities : history
  clients ||--o{ viewings : attends
  properties ||--o{ viewings : shown_in
  properties ||--o{ offers : receives
  properties ||--o{ deals : closes_in
  deals ||--o{ deal_participants : includes
  tasks ||--o{ reminders : triggers
  clients ||--o{ conversations : talks_in
  conversations ||--o{ messages : contains
  agent_runs ||--o{ pending_questions : raises
  knowledge_documents ||--o{ knowledge_chunks : split_into
```

Also: `notifications`, `audit_logs`.

## Conventions
- UUID primary keys; `created_at` / `updated_at` with time zone (UTC). Convert to Jalali only in the UI.
- Money is `NUMERIC(20,2)` with a `currency` column (`IRT` Toman by default).
- Rentals use `deposit_amount` (rahn) and `monthly_rent` (ejare). Sales use `sale_price`.
- Locations are `geography(Point, 4326)`, so distances are in metres.
- Enums are VARCHAR with CHECK constraints.

## Changing the schema
```bash
alembic revision --autogenerate -m "describe change"   # review the file before applying
alembic upgrade head
```
Changing `EMBEDDING_DIM` needs a migration that alters `knowledge_chunks.embedding` and re-indexes all
documents. HNSW indexes on `vector` support at most 2000 dimensions.
