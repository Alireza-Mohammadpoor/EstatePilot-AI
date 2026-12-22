from fastapi import APIRouter

from app.integrations.n8n.router import router as n8n
from app.integrations.telegram.router import router as telegram
from app.modules.activities.router import router as activities
from app.modules.ai.router import router as ai
from app.modules.analytics.router import router as analytics
from app.modules.auth.router import router as auth
from app.modules.clients.router import router as clients
from app.modules.conversations.router import router as conversations
from app.modules.crm.router import router as crm
from app.modules.dashboard.router import router as dashboard
from app.modules.deals.router import router as deals
from app.modules.knowledge_base.router import router as knowledge
from app.modules.leads.router import router as leads
from app.modules.messages.router import router as messages
from app.modules.notifications.router import router as notifications
from app.modules.offers.router import router as offers
from app.modules.properties.router import router as properties
from app.modules.tasks.router import reminders_router
from app.modules.tasks.router import router as tasks
from app.modules.users.router import router as users
from app.modules.viewings.router import router as viewings

api_router = APIRouter()
for prefix, router, tag in (
    ("/auth", auth, "auth"), ("/users", users, "users"), ("/dashboard", dashboard, "dashboard"),
    ("/properties", properties, "properties"), ("/clients", clients, "clients"), ("/leads", leads, "leads"),
    ("/crm", crm, "crm"), ("/activities", activities, "activities"), ("/viewings", viewings, "viewings"),
    ("/offers", offers, "offers"), ("/deals", deals, "deals"), ("/tasks", tasks, "tasks"),
    ("/reminders", reminders_router, "tasks"), ("/conversations", conversations, "conversations"),
    ("/conversations", messages, "messages"), ("/notifications", notifications, "notifications"),
    ("/analytics", analytics, "analytics"), ("/ai", ai, "ai"), ("/knowledge", knowledge, "knowledge"),
    ("/integrations/telegram", telegram, "telegram"), ("/integrations/n8n", n8n, "n8n"),
):
    api_router.include_router(router, prefix=prefix, tags=[tag])
