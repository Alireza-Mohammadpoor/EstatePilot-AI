# Infrastructure audit (22 December 2026)

## Findings and fixes

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | Blocker | `infra/postgres/Dockerfile` used `postgis/postgis:16-3.4` (Debian bullseye). PGDG removed `bullseye-pgdg` from apt.postgresql.org, so `apt-get update` would fail and the image could not be built. | Base changed to `postgis/postgis:16-3.7` (trixie). Still PostgreSQL 16. |
| 2 | High | DB health check used the Unix socket, which answers during first initialisation while TCP is closed. The backend could start too early and exit. | `pg_isready -h 127.0.0.1`, plus a start period. |
| 3 | High | The seed script accepted admin emails (for example `.local`) that the login endpoint rejects. | Seed validates email and password first. Login logic unchanged. |
| 4 | Medium | Frontend and polling did not wait for a working, migrated backend. | Backend and frontend health checks; dependencies wait for `healthy`. |
| 5 | Medium | Backend and frontend ports were published on all interfaces (development servers, `/docs` enabled). | Bound to `127.0.0.1`. |
| 6 | Medium | Hot reload relies on file events that Windows bind mounts do not deliver. | Polling watchers enabled. |
| 7 | Medium | Python dependencies were version ranges, so builds could differ from what was tested. | Added `backend/constraints.txt`. |
| 8 | Low | n8n image was `latest`; secure cookie could block local HTTP login. | Pinned 2.49.9; `N8N_SECURE_COOKIE=false` (localhost only). |
| 9 | Low | Production frontend stage did not set the listen address. | `HOSTNAME=0.0.0.0`. |
| 10 | Low | Polling gave up on the first failure; Uvicorn was not the main process; no line-ending rules. | `restart: on-failure:5`, `exec`, `.gitattributes`. |

Added: `scripts/check-env.ps1`, `backend/tests/test_infrastructure.py`.

## How it was tested

The audit sandbox is Linux and **cannot download Docker images**. A Docker daemon was available, so local
**stand-in images** were built from the sandbox's Ubuntu filesystem and tagged with the upstream names
(`postgis/postgis:16-3.7`, `python:3.12-slim`, `node:22-alpine`). The project's `docker-compose.yml` and
Dockerfiles were used unmodified; a temporary override only set the build network to `host`.

This tests Compose wiring and application behaviour. It does **not** test the real images: the stand-ins use
Ubuntu (PostGIS 3.4, pgvector 0.6), a script imitating the official PostgreSQL entrypoint, preinstalled
Python packages, and an extra CA certificate for the sandbox proxy.

### Executed
- `docker compose config` for all profiles
- Build of the db, backend, frontend (dev and prod) and polling images from the project Dockerfiles
- `up` to healthy; automatic migration; `alembic check`; seed, repeated seed and rejected unsafe email
- Login and API calls from the host through the Next.js proxy; creating a client
- Data kept across `down` / `up`; backend and frontend hot reload (on Linux)
- Polling without a token (five restarts, then stops)
- Polling against a **fake** Bot API: `/start` recorded client, conversation, message and lead, and replied
- Clean `pip install` with constraints in a new virtual environment; `npm ci` in the frontend build
- Backend tests and lint; frontend type check, lint and build
- `check-env.ps1` with PowerShell 7.4 on Linux (valid, invalid, BOM/CRLF, UTF-16, missing)
- Production frontend container serving the login page; Git ignore rules

### Not executed
- Pulling or building with the real upstream images, including `apt-get install postgresql-16-pgvector` on trixie
- Anything on Windows, Docker Desktop or Windows PowerShell 5.1
- Starting n8n (its image tag was also not pulled; the version comes from the npm registry)
- Live Telegram, LLM or embedding services

## Observed, deliberately unchanged
- **Admins are not notified of new Telegram messages.** Unassigned conversations notify only users with the
  `manager` role. Give a user that role, or decide whether admins should be included.
- An agent can still reference another agent's client in new records (see `IMPLEMENTATION_STATUS.md`).
- Containers run development servers, and the backend runs as root. Not a production deployment.
- If you somehow have a database volume from the old bullseye image, dump and restore it instead of reusing it:
  the operating system change can corrupt text indexes.

## Sources for finding 1 and the n8n setting
- https://github.com/postgis/docker-postgis (move to trixie, October 2026)
- https://github.com/ProjectSidewalk/SidewalkWebpage/issues/5626 (bullseye-pgdg returning 404)
- The published `n8n-core` package: an empty `N8N_ENCRYPTION_KEY` is treated as unset.
