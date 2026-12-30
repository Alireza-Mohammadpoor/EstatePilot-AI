# API endpoints

Base prefix `/api/v1`. Interactive docs at `/docs`. All routes need a Bearer token except
login, refresh, the Telegram webhook (secret header) and n8n routes (token header).
Generic list routes also accept resource filters such as `status` or `stage` as query parameters.

- `POST` `/api/v1/auth/login`
- `POST` `/api/v1/auth/refresh`
- `GET` `/api/v1/auth/me`
- `GET POST` `/api/v1/users`
- `PATCH` `/api/v1/users/{user_id}`
- `GET` `/api/v1/dashboard/summary`
- `GET POST` `/api/v1/properties`
- `GET PATCH` `/api/v1/properties/{property_id}`
- `GET POST` `/api/v1/clients`
- `GET PATCH` `/api/v1/clients/{item_id}`
- `GET POST` `/api/v1/leads`
- `GET PATCH` `/api/v1/leads/{item_id}`
- `GET` `/api/v1/crm/clients/{client_id}/profile`
- `POST` `/api/v1/crm/clients/{client_id}/requirements`
- `GET` `/api/v1/crm/requirements/{requirement_id}/matches`
- `GET POST` `/api/v1/activities`
- `GET PATCH` `/api/v1/activities/{item_id}`
- `GET POST` `/api/v1/viewings`
- `GET PATCH` `/api/v1/viewings/{item_id}`
- `GET POST` `/api/v1/offers`
- `GET PATCH` `/api/v1/offers/{item_id}`
- `GET POST` `/api/v1/deals`
- `GET PATCH` `/api/v1/deals/{item_id}`
- `GET POST` `/api/v1/tasks`
- `GET PATCH` `/api/v1/tasks/{item_id}`
- `POST` `/api/v1/reminders`
- `GET` `/api/v1/conversations`
- `POST` `/api/v1/conversations/{conversation_id}/assign`
- `GET POST` `/api/v1/conversations/{conversation_id}/messages`
- `GET` `/api/v1/notifications`
- `POST` `/api/v1/notifications/{notification_id}/read`
- `GET` `/api/v1/analytics/lead-funnel`
- `GET` `/api/v1/analytics/agent-performance`
- `POST` `/api/v1/ai/agents/{agent_name}/run`
- `GET` `/api/v1/ai/pending-questions`
- `POST` `/api/v1/ai/pending-questions/{question_id}/answer`
- `GET POST` `/api/v1/knowledge/documents`
- `POST` `/api/v1/knowledge/documents/{document_id}/reindex`
- `POST` `/api/v1/knowledge/search`
- `POST` `/api/v1/integrations/telegram/webhook`
- `POST` `/api/v1/integrations/n8n/reminders/dispatch`
- `GET` `/health`

## Knowledge documents (added in Phase 1)
- `POST` `/api/v1/knowledge/documents/upload` (multipart: file, title, source_type, visibility, property_id)
- `PATCH DELETE` `/api/v1/knowledge/documents/{document_id}`
