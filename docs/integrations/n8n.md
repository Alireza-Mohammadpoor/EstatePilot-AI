# n8n

Start with `docker compose --profile automation up` and set `N8N_ENCRYPTION_KEY` in `.env` first.

## n8n to backend
Set `N8N_INBOUND_TOKEN`. In a workflow, add a **Schedule Trigger** (every minute) and an **HTTP Request** node:
`POST http://backend:8000/api/v1/integrations/n8n/reminders/dispatch` with header `X-N8N-Token`.
This turns due reminders into notifications (row locks prevent double delivery). Without this workflow,
**reminders are not delivered**.

## Backend to n8n
`integrations/n8n/client.py::trigger_workflow` posts JSON with an `X-EstatePilot-Signature` header
(HMAC-SHA256 of the raw body using `N8N_WEBHOOK_SECRET`). No business event calls it yet. The n8n workflow
must verify the signature itself.
