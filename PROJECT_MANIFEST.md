# Project manifest

| File | Purpose |
|---|---|
| `.env.example` | Environment variable template |
| `.gitattributes` | Line ending rules |
| `.gitignore` | Git exclusions |
| `IMPLEMENTATION_STATUS.md` | Implemented, scaffolded and remaining work |
| `PROJECT_MANIFEST.md` | This file list |
| `README.md` | Overview and setup |
| `backend/.dockerignore` | Docker build exclusions |
| `backend/.env.example` | Environment variable template |
| `backend/Dockerfile` | Container image |
| `backend/alembic.ini` | Alembic settings |
| `backend/app/__init__.py` | Python package marker |
| `backend/app/agents/__init__.py` | Python package marker |
| `backend/app/agents/common/__init__.py` | Python package marker |
| `backend/app/agents/common/graph.py` | Shared LangGraph workflow |
| `backend/app/agents/common/tools.py` | Restricted agent tools |
| `backend/app/agents/customer_support/__init__.py` | Python package marker |
| `backend/app/agents/customer_support/agent.py` | Agent instructions and allowed tools |
| `backend/app/agents/follow_up/__init__.py` | Python package marker |
| `backend/app/agents/follow_up/agent.py` | Agent instructions and allowed tools |
| `backend/app/agents/lead_qualification/__init__.py` | Python package marker |
| `backend/app/agents/lead_qualification/agent.py` | Agent instructions and allowed tools |
| `backend/app/agents/manager_assistant/__init__.py` | Python package marker |
| `backend/app/agents/manager_assistant/agent.py` | Agent instructions and allowed tools |
| `backend/app/agents/property_matching/__init__.py` | Python package marker |
| `backend/app/agents/property_matching/agent.py` | Agent instructions and allowed tools |
| `backend/app/agents/registry.py` | Model or agent registry |
| `backend/app/api/__init__.py` | Python package marker |
| `backend/app/api/crud.py` | Generic CRUD router |
| `backend/app/api/deps.py` | Auth and permission dependencies |
| `backend/app/api/router.py` | HTTP routes |
| `backend/app/core/__init__.py` | Python package marker |
| `backend/app/core/config.py` | Environment settings |
| `backend/app/core/enums.py` | Domain enums |
| `backend/app/core/permissions.py` | Permission definitions |
| `backend/app/core/schemas.py` | Request, response or shared schemas |
| `backend/app/core/security.py` | Password hashing and JWT |
| `backend/app/db/__init__.py` | Python package marker |
| `backend/app/db/base.py` | Base classes or provider interface |
| `backend/app/db/registry.py` | Model or agent registry |
| `backend/app/db/session.py` | Database or cookie session handling |
| `backend/app/integrations/__init__.py` | Python package marker |
| `backend/app/integrations/embeddings/__init__.py` | Python package marker |
| `backend/app/integrations/embeddings/base.py` | Base classes or provider interface |
| `backend/app/integrations/llm/__init__.py` | Python package marker |
| `backend/app/integrations/llm/base.py` | Base classes or provider interface |
| `backend/app/integrations/llm/factory.py` | Provider selection |
| `backend/app/integrations/llm/openai_compatible.py` | LLM HTTP adapter |
| `backend/app/integrations/n8n/__init__.py` | Python package marker |
| `backend/app/integrations/n8n/client.py` | Signed n8n trigger |
| `backend/app/integrations/n8n/router.py` | HTTP routes |
| `backend/app/integrations/storage/__init__.py` | Python package marker |
| `backend/app/integrations/storage/local.py` | Local file storage |
| `backend/app/integrations/telegram/__init__.py` | Python package marker |
| `backend/app/integrations/telegram/gateway.py` | Telegram Bot API wrapper |
| `backend/app/integrations/telegram/handlers.py` | aiogram handlers |
| `backend/app/integrations/telegram/inbound.py` | Inbound messages and CRM linking |
| `backend/app/integrations/telegram/router.py` | HTTP routes |
| `backend/app/integrations/telegram/service.py` | Sending, sharing, notifications, escalation |
| `backend/app/main.py` | FastAPI entry point |
| `backend/app/modules/__init__.py` | Python package marker |
| `backend/app/modules/activities/__init__.py` | Python package marker |
| `backend/app/modules/activities/models.py` | Database models |
| `backend/app/modules/activities/router.py` | HTTP routes |
| `backend/app/modules/ai/__init__.py` | Python package marker |
| `backend/app/modules/ai/models.py` | Database models |
| `backend/app/modules/ai/router.py` | HTTP routes |
| `backend/app/modules/analytics/__init__.py` | Python package marker |
| `backend/app/modules/analytics/router.py` | HTTP routes |
| `backend/app/modules/audit/__init__.py` | Python package marker |
| `backend/app/modules/audit/models.py` | Database models |
| `backend/app/modules/auth/__init__.py` | Python package marker |
| `backend/app/modules/auth/router.py` | HTTP routes |
| `backend/app/modules/clients/__init__.py` | Python package marker |
| `backend/app/modules/clients/models.py` | Database models |
| `backend/app/modules/clients/router.py` | HTTP routes |
| `backend/app/modules/clients/schemas.py` | Request, response or shared schemas |
| `backend/app/modules/conversations/__init__.py` | Python package marker |
| `backend/app/modules/conversations/models.py` | Database models |
| `backend/app/modules/conversations/router.py` | HTTP routes |
| `backend/app/modules/crm/__init__.py` | Python package marker |
| `backend/app/modules/crm/router.py` | HTTP routes |
| `backend/app/modules/dashboard/__init__.py` | Python package marker |
| `backend/app/modules/dashboard/router.py` | HTTP routes |
| `backend/app/modules/deals/__init__.py` | Python package marker |
| `backend/app/modules/deals/models.py` | Database models |
| `backend/app/modules/deals/router.py` | HTTP routes |
| `backend/app/modules/knowledge_base/__init__.py` | Python package marker |
| `backend/app/modules/knowledge_base/models.py` | Database models |
| `backend/app/modules/knowledge_base/router.py` | HTTP routes |
| `backend/app/modules/leads/__init__.py` | Python package marker |
| `backend/app/modules/leads/models.py` | Database models |
| `backend/app/modules/leads/router.py` | HTTP routes |
| `backend/app/modules/messages/__init__.py` | Python package marker |
| `backend/app/modules/messages/models.py` | Database models |
| `backend/app/modules/messages/router.py` | HTTP routes |
| `backend/app/modules/notifications/__init__.py` | Python package marker |
| `backend/app/modules/notifications/models.py` | Database models |
| `backend/app/modules/notifications/router.py` | HTTP routes |
| `backend/app/modules/offers/__init__.py` | Python package marker |
| `backend/app/modules/offers/models.py` | Database models |
| `backend/app/modules/offers/router.py` | HTTP routes |
| `backend/app/modules/properties/__init__.py` | Python package marker |
| `backend/app/modules/properties/matching.py` | Rule-based property matching |
| `backend/app/modules/properties/models.py` | Database models |
| `backend/app/modules/properties/router.py` | HTTP routes |
| `backend/app/modules/properties/schemas.py` | Request, response or shared schemas |
| `backend/app/modules/tasks/__init__.py` | Python package marker |
| `backend/app/modules/tasks/models.py` | Database models |
| `backend/app/modules/tasks/router.py` | HTTP routes |
| `backend/app/modules/users/__init__.py` | Python package marker |
| `backend/app/modules/users/models.py` | Database models |
| `backend/app/modules/users/router.py` | HTTP routes |
| `backend/app/modules/users/schemas.py` | Request, response or shared schemas |
| `backend/app/modules/viewings/__init__.py` | Python package marker |
| `backend/app/modules/viewings/models.py` | Database models |
| `backend/app/modules/viewings/router.py` | HTTP routes |
| `backend/app/rag/__init__.py` | Python package marker |
| `backend/app/rag/chunking.py` | Document chunking |
| `backend/app/rag/ingestion.py` | Embedding and indexing |
| `backend/app/rag/retrieval.py` | Vector retrieval |
| `backend/app/utils/__init__.py` | Python package marker |
| `backend/app/utils/phone.py` | Phone normalization |
| `backend/app/utils/text.py` | Persian text normalization |
| `backend/app/workflows/__init__.py` | Python package marker |
| `backend/app/workflows/reminders.py` | Due reminder dispatch |
| `backend/constraints.txt` | Pinned Python versions |
| `backend/migrations/env.py` | Async migration environment |
| `backend/migrations/script.py.mako` | Migration template |
| `backend/migrations/versions/0001_initial_schema.py` | Initial schema migration |
| `backend/pyproject.toml` | pytest and ruff settings |
| `backend/requirements-dev.txt` | Test and lint dependencies |
| `backend/requirements.txt` | Runtime dependencies |
| `backend/scripts/__init__.py` | Python package marker |
| `backend/scripts/seed.py` | Create roles and first admin |
| `backend/scripts/telegram_polling.py` | Run the bot by long polling |
| `backend/scripts/telegram_set_webhook.py` | Register the Telegram webhook |
| `backend/tests/__init__.py` | Python package marker |
| `backend/tests/conftest.py` | Test configuration |
| `backend/tests/test_ai.py` | Agent guardrail, tools and chunking tests |
| `backend/tests/test_core.py` | Auth, RBAC, phone and schema tests |
| `backend/tests/test_infrastructure.py` | Compose, env and seed checks |
| `backend/tests/test_integration.py` | Database end-to-end tests |
| `docker-compose.yml` | Database, backend, frontend and optional services |
| `docs/ai/agents-and-rag.md` | Documentation: agents and rag |
| `docs/api/endpoints.md` | Documentation: endpoints |
| `docs/architecture/overview.md` | Documentation: overview |
| `docs/database/schema.md` | Documentation: schema |
| `docs/development/infrastructure-audit.md` | Documentation: infrastructure audit |
| `docs/development/setup.md` | Documentation: setup |
| `docs/integrations/n8n.md` | Documentation: n8n |
| `docs/integrations/telegram.md` | Documentation: telegram |
| `frontend/.dockerignore` | Docker build exclusions |
| `frontend/.env.example` | Environment variable template |
| `frontend/Dockerfile` | Container image |
| `frontend/components.json` | shadcn CLI settings |
| `frontend/eslint.config.mjs` | ESLint settings |
| `frontend/next-env.d.ts` | Next.js types |
| `frontend/next.config.ts` | Next.js settings |
| `frontend/package-lock.json` | Locked dependency versions |
| `frontend/package.json` | Frontend dependencies and scripts |
| `frontend/postcss.config.mjs` | PostCSS settings |
| `frontend/public/robots.txt` | Block search indexing |
| `frontend/src/app/(auth)/login/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/ai-assistant/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/analytics/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/calendar/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/clients/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/conversations/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/crm/[clientId]/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/crm/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/dashboard/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/deals/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/error.tsx` | Error boundary |
| `frontend/src/app/(dashboard)/knowledge-base/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/layout.tsx` | Layout |
| `frontend/src/app/(dashboard)/leads/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/loading.tsx` | Loading state |
| `frontend/src/app/(dashboard)/offers/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/properties/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/settings/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/tasks/page.tsx` | Route page |
| `frontend/src/app/(dashboard)/viewings/page.tsx` | Route page |
| `frontend/src/app/api/auth/login/route.ts` | Server route (auth or API proxy) |
| `frontend/src/app/api/auth/logout/route.ts` | Server route (auth or API proxy) |
| `frontend/src/app/api/proxy/[...path]/route.ts` | Server route (auth or API proxy) |
| `frontend/src/app/globals.css` | Palette and base styles |
| `frontend/src/app/layout.tsx` | Layout |
| `frontend/src/app/page.tsx` | Route page |
| `frontend/src/app/providers.tsx` | TanStack Query provider |
| `frontend/src/components/ai/assistant-panel.tsx` | Manager assistant input |
| `frontend/src/components/ai/pending-questions.tsx` | Approval queue |
| `frontend/src/components/crm/client-profile.tsx` | CRM profile view |
| `frontend/src/components/dashboard/summary-cards.tsx` | Dashboard figures |
| `frontend/src/components/layout/app-shell.tsx` | Responsive frame |
| `frontend/src/components/layout/sidebar-nav.tsx` | Permission-aware navigation |
| `frontend/src/components/leads/lead-pipeline.tsx` | Lead stages board |
| `frontend/src/components/shared/data-table.tsx` | Generic table |
| `frontend/src/components/shared/page-header.tsx` | Page heading |
| `frontend/src/components/shared/planned-module.tsx` | Not-yet-built notice |
| `frontend/src/components/shared/resource-list.tsx` | List screen with filters and paging |
| `frontend/src/components/shared/states.tsx` | Loading, error and empty states |
| `frontend/src/components/ui/badge.tsx` | UI primitive: badge |
| `frontend/src/components/ui/button.tsx` | UI primitive: button |
| `frontend/src/components/ui/card.tsx` | UI primitive: card |
| `frontend/src/components/ui/input.tsx` | UI primitive: input |
| `frontend/src/components/ui/label.tsx` | UI primitive: label |
| `frontend/src/components/ui/skeleton.tsx` | UI primitive: skeleton |
| `frontend/src/components/ui/table.tsx` | UI primitive: table |
| `frontend/src/config/navigation.ts` | Menu entries |
| `frontend/src/features/auth/login-form.tsx` | Validated login form |
| `frontend/src/features/resources/index.ts` | List definitions or locale selection |
| `frontend/src/hooks/use-api-query.ts` | Query hook |
| `frontend/src/hooks/use-current-user.ts` | Current user hook |
| `frontend/src/lib/api/client.ts` | Browser API client |
| `frontend/src/lib/auth/permissions.ts` | UI permission check |
| `frontend/src/lib/auth/session.ts` | Auth cookie helpers |
| `frontend/src/lib/i18n/fa.ts` | Persian copy |
| `frontend/src/lib/i18n/index.ts` | List definitions or locale selection |
| `frontend/src/lib/utils/cn.ts` | Class merging |
| `frontend/src/lib/utils/format.ts` | Persian numbers, money, Jalali dates |
| `frontend/src/middleware.ts` | Redirect signed-out users |
| `frontend/src/types/api.ts` | API types |
| `frontend/src/validations/auth.ts` | Login validation |
| `frontend/tailwind.config.ts` | Theme tokens |
| `frontend/tsconfig.json` | TypeScript settings |
| `infra/postgres/Dockerfile` | Container image |
| `infra/postgres/init/01-extensions.sql` | Enable PostGIS and pgvector |
| `scripts/check-env.ps1` | PowerShell check of .env |
