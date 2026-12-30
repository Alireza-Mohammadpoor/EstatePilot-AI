# Phase 1 merge report and integration guide

Base: `estatepilot-live.zip`. Phase 2 was **not** started. Your project, database and Docker volumes were not touched; all work used a copy and a throwaway local PostgreSQL.

## Test results

| Suite | Before (untouched live) | After |
|---|---|---|
| Backend | 135 passed, 5 failed | 185 passed, 3 failed |
| Backend, including the 20 new assistant tests run on live code | 155 passed, 5 failed | (in the row above) |
| Agent Core | 127 passed | 151 passed |

No new failures. The 20 assistant tests passed on the untouched code before the merge and pass after it. The Telegram Bot API and the LLM are faked in them; handlers, services and PostgreSQL are real.

Remaining failures, all present before the merge:

- `test_env_example_documents_every_compose_variable` and `test_secrets_are_ignored_and_template_is_blank`: the ZIP has no root `.env.example`.
- `test_valid_confidence_is_still_accepted["0.9"]`: a confidence sent as a string is rejected. If your model did this, the assistant would treat the message as not understood. Left unchanged.

Fixed: the two tests that expected the `set LLM_PROVIDER` hint in the error message.

Not tested: real LLM, real Telegram, real embedding service, Docker build or start-up, your data, Windows.

## Behavior

The Persian assistant, Telegram handlers, `/take`, `/release` and staff replies have no code changes. The assistant does not search the knowledge base.

What does change:

- **Retries.** A fast transient LLM failure (429, 5xx, connection error) is now tried twice.
- **Timeouts.** `LLM_TIMEOUT_SECONDS` stays at 60, unlike the 18 proposed in the audit, so a slow provider that works today is not cut off. The assistant still stops at 40 s, so a hung call is not retried there. Setting 18 enables that, but drops any call slower than 18 s.
- **60 s now limits a whole attempt** on other AI routes, not each network step.
- **Knowledge visibility.** Every existing document becomes `internal`. When running agents through the API, only the manager assistant (for users with `knowledge:read`) sees internal documents; other agents see nothing until you publish documents with `PATCH /api/v1/knowledge/documents/{id}` and `{"visibility": "public"}` (path as listed in `docs/api/endpoints.md`).
- **New:** PDF, DOCX, Markdown and TXT upload, and document update and delete.

Still open from the audit (planned for durable mode in Phase 2): a redelivered update after a crash can answer twice or be lost, and a `/take` during a send can let one more reply through.

## Files

Added:
- `backend/app/rag/context.py`
- `backend/app/rag/extraction.py`
- `backend/app/rag/normalization.py`
- `backend/migrations/versions/0003_knowledge_visibility.py`
- `backend/packages/agent-core/src/agentcore/retry.py`
- `backend/packages/agent-core/tests/test_reliability.py`
- `backend/scripts/reindex_knowledge.py`
- `backend/tests/test_migrations.py`
- `backend/tests/test_phase1_compat.py`
- `backend/tests/test_rag_integration.py`
- `backend/tests/test_rag_units.py`
- `backend/tests/test_telegram_assistant.py`
- `docs/PHASE1_MERGE_REPORT.md`

Modified:
- `backend/.env.example`
- `backend/app/agents/common/tools.py`
- `backend/app/core/config.py`
- `backend/app/core/enums.py`
- `backend/app/integrations/embeddings/base.py`
- `backend/app/integrations/llm/factory.py`
- `backend/app/modules/ai/router.py`
- `backend/app/modules/knowledge_base/models.py`
- `backend/app/modules/knowledge_base/router.py`
- `backend/app/rag/chunking.py`
- `backend/app/rag/retrieval.py`
- `backend/constraints.txt`
- `backend/packages/agent-core/CHANGELOG.md`
- `backend/packages/agent-core/README.md`
- `backend/packages/agent-core/src/agentcore/errors.py`
- `backend/packages/agent-core/src/agentcore/events.py`
- `backend/packages/agent-core/src/agentcore/graph.py`
- `backend/packages/agent-core/src/agentcore/guardrails.py`
- `backend/packages/agent-core/src/agentcore/providers/openai_compatible.py`
- `backend/packages/agent-core/src/agentcore/runner.py`
- `backend/packages/agent-core/src/agentcore/spec.py`
- `backend/requirements.txt`
- `docker-compose.yml`
- `docs/ai/agents-and-rag.md`
- `docs/api/endpoints.md`

Deleted from your project: none. Left out of the ZIP only: `estatepilot-current.zip`, `.ruff_cache`, `.pytest_cache`, `tsconfig.tsbuildinfo`.

## Integration

Do not replace your project folder with the ZIP; it has no `.env`. Apply the patch on a new branch. Commands are for PowerShell or a Unix shell, from the project root. **None of the Docker commands below were run.**

### 1. Back up and check the revision (old code still in place)

```
docker compose up -d db backend
docker compose exec backend alembic current
docker compose exec db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/before-phase1.dump'
docker compose cp db:/tmp/before-phase1.dump ./before-phase1.dump
```

`alembic current` must show `0002`. If it shows anything else, stop. Keep the dump out of Git.

### 2. Apply

```
docker compose --profile telegram-polling stop backend telegram-polling
git checkout -b phase1-merge
git apply --check path/to/estatepilot-phase1.patch
git apply path/to/estatepilot-phase1.patch
```

Commit your own uncommitted work first. If `--check` fails, your files differ from the ZIP: stop and do not force it. Without Git, work on a copy of the folder, but note that a copy still uses the same volumes (see step 3).

If you have a root `.env.example`, add `LLM_TIMEOUT_SECONDS=60`, `LLM_MAX_ATTEMPTS=2`, `RAG_MIN_SIMILARITY=0.0` and `RAG_REQUIRE_CONTEXT=false`. Your `.env` needs no change.

### 3. Rehearse on a separate database

1. Use a second copy of the merged folder with its own `.env`.
2. In that `.env`, **blank `TELEGRAM_BOT_TOKEN` and `TELEGRAM_WEBHOOK_URL`**, and set unused `DB_PORT` and `BACKEND_PORT` values.
3. **Always pass `-p estatepilot-rehearsal`.** The compose file fixes the project name, so without it you get your real volumes.

```
docker compose -p estatepilot-rehearsal up -d db
docker compose -p estatepilot-rehearsal cp path/to/before-phase1.dump db:/tmp/b.dump
docker compose -p estatepilot-rehearsal exec db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner /tmp/b.dump'
docker compose -p estatepilot-rehearsal up -d --build backend
docker compose -p estatepilot-rehearsal exec backend alembic current
```

Expect `0003 (head)`. Compare a few record counts with the original.

### 4. Upgrade the real database

The backend runs `alembic upgrade head` when it starts, so do this only after step 3. A rebuild is required (new dependency and Agent Core code).

```
docker compose --profile telegram-polling build backend telegram-polling
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic current
docker compose up -d
```

If you use polling: `docker compose --profile telegram-polling up -d`.

### 5. Verify

1. Send a Persian request and answer the follow-up questions; check the listings against the database.
2. Ask about a viewing; the manager should get a notice.
3. Reply to the notice; the customer should receive it and the assistant should stay silent.
4. Reply `/release` to the notice and confirm the assistant answers again, then reply `/take` and confirm it stops.
5. Check the backend log for errors.

Optional: `docker compose exec backend python -m scripts.reindex_knowledge --all` applies the new Persian normalization to existing documents. It calls your embedding provider and may cost money.

### Rollback

Downgrade **while the new code is still in place**; the old code cannot start on a `0003` database.

```
docker compose --profile telegram-polling stop backend telegram-polling
docker compose run --rm backend alembic downgrade 0002
```

Then switch back to your previous branch and rebuild. The downgrade removes only the visibility column, so publish settings are lost.
