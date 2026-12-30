"""Client CRUD endpoints."""

from app.api.crud import make_crud_router
from app.modules.clients.models import Client
from app.modules.clients.schemas import ClientCreate, ClientRead, ClientUpdate

router = make_crud_router(
    model=Client,
    resource="clients",
    read_schema=ClientRead,
    create_schema=ClientCreate,
    update_schema=ClientUpdate,
    search_fields=("full_name", "phone"),
    scope_field="assigned_agent_id",
)