# Implementation status

## Verification status

Details and limits: `docs/development/infrastructure-audit.md`.

### Executed and passing
- Backend: `ruff`; all tests, including integration tests on real PostgreSQL 16 + PostGIS + pgvector
- Migration: upgrade, downgrade, `alembic check`, automatic run at container start
- Frontend: type check, ESLint, production build
- Docker Compose with **stand-in base images**: builds, health checks, migration, seed, login through the proxy,
  data persistence, hot reload, polling service (without token, and against a fake Bot API)
- `scripts/check-env.ps1` on PowerShell 7 for Linux

### Not verified
- The real upstream Docker images (no registry access)
- Windows, Docker Desktop, Windows PowerShell 5.1
- n8n startup; live Telegram, LLM or embedding services
- Visual, mobile or accessibility checks; there are no frontend tests

## Implemented
- Login, refresh, RBAC, agent record scoping, basic audit log
- APIs: users, properties (geo filter), clients, leads, viewings, offers, deals, tasks, activities
- CRM client profile, requirements, rule-based property matching
- Telegram inbound recording, client linking, escalation, employee replies
- Knowledge documents, chunking, indexing and search; pending-question queue
- RTL UI: login, dashboard, lists, lead pipeline, client profile, assistant, pending questions

## Scaffolded (partial)
- AI agents: shared LangGraph flow; no domain-specific logic, run memory or resume after approval
- Analytics: two API aggregates; the UI page is a placeholder
- Notifications: API only, no UI
- Reminders: created via API; delivery needs the n8n schedule
- Property media: table, local storage and Telegram sharing function; no upload or share endpoint
- n8n outbound trigger: client function only

## Not started
- Create/edit forms in the UI (only login, assistant and answer inputs exist)
- Calendar, settings and user management screens
- AI auto-reply on Telegram; staff Telegram linking
- English localization, dark mode, Jalali date input

## Fix before production
1. **Reference authorization**: an agent who knows an ID can create a viewing, offer, deal, task or activity
   against another agent's client. Validate referenced records on create and update.
2. Login rate limiting; refresh-token revocation and logout on the server.
3. State-transition rules (deal, offer, property status) and viewing overlap checks.
4. Backups, HTTPS, a secrets store, structured logging and monitoring.
5. Audit coverage is partial (for example reminders and message sends are not logged).
6. Run behind a production setup (non-root containers, no dev servers, HTTPS).
7. Admins receive no notification for new Telegram messages (only the `manager` role does).

## Suggested order
Authorization checks, then property and client forms with photo upload, then the Telegram workflow in the UI,
then the lead-qualification agent with real tools, then analytics.
