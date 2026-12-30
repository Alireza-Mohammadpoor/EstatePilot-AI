"""Record-level authorization on top of the role permissions.

A user reaches a CRM record when they own it or their role holds `<resource>:read_all`. Writing still
needs `<resource>:write`, which the endpoints check. Properties are shared office listings: linking one
only needs `properties:read`.

Every id a request links to is checked here, including the customer behind a linked lead, deal or
offer. Parent rows are share-locked until the transaction ends, so ownership cannot change between
the check and the write.
"""

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.clients.models import Client
from app.modules.deals.models import Deal
from app.modules.leads.models import Lead
from app.modules.offers.models import Offer
from app.modules.properties.models import Property
from app.modules.tasks.models import Task
from app.modules.users.models import User

# model -> (permission resource, owner attribute)
OWNERSHIP = {
    Client: ("clients", "assigned_agent_id"),
    Lead: ("leads", "assigned_agent_id"),
    Deal: ("deals", "agent_id"),
    Offer: ("offers", "created_by_id"),
    Task: ("tasks", "assignee_id"),
}

# payload field -> linked model
LINKS = {
    "client_id": Client,
    "owner_client_id": Client,
    "lead_id": Lead,
    "deal_id": Deal,
    "parent_offer_id": Offer,
    "property_id": Property,
}


def _not_found() -> HTTPException:
    # Same answer for "missing" and "not yours", so ids cannot be probed.
    return HTTPException(status.HTTP_404_NOT_FOUND, "Not found")


def _inconsistent() -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Linked records do not belong together")


def can_access(user: User, obj: Any) -> bool:
    if isinstance(obj, Property):
        return user.has_permission("properties:read")
    resource, owner = OWNERSHIP[type(obj)]
    return user.has_permission(f"{resource}:read_all") or getattr(obj, owner) == user.id


async def require_access(session: AsyncSession, user: User, model: type, item_id: uuid.UUID) -> Any:
    """Load a referenced row with a share lock, or raise 404."""
    obj = await session.scalar(
        select(model).where(model.id == item_id)
        .with_for_update(read=True).execution_options(populate_existing=True)
    )
    if obj is None or not can_access(user, obj):
        raise _not_found()
    return obj


async def authorize_links(
    session: AsyncSession, user: User, values: dict[str, Any], *,
    check_consistency: bool = True, same_property: bool = False,
) -> None:
    """`values` holds the link fields a record will have; other keys are ignored.

    `same_property` (offers): the property must match the one on the linked deal and parent offer.
    """
    linked = {
        field: await require_access(session, user, model, values[field])
        for field, model in LINKS.items()
        if values.get(field) is not None
    }
    parents = [obj for field, obj in linked.items() if field in ("lead_id", "deal_id", "parent_offer_id")]
    # The chain: access to a lead, deal or offer is not enough without access to its customer.
    for client_id in {p.client_id for p in parents}:
        await require_access(session, user, Client, client_id)
    if not check_consistency:
        return
    customers = {p.client_id for p in parents}
    if "client_id" in linked:
        customers.add(linked["client_id"].id)
    if len(customers) > 1:
        raise _inconsistent()
    if same_property and "property_id" in linked:
        for field in ("deal_id", "parent_offer_id"):
            if field in linked and linked[field].property_id != linked["property_id"].id:
                raise _inconsistent()


def within_own_clients(model: type, user: User) -> list:
    """List/read filter: every customer the row points at, directly or through a parent, is the user's."""
    mine = select(Client.id).where(Client.assigned_agent_id == user.id)
    conditions = []
    if hasattr(model, "client_id"):
        conditions.append(or_(model.client_id.is_(None), model.client_id.in_(mine)))
    for field, parent in (("lead_id", Lead), ("deal_id", Deal)):
        if hasattr(model, field):
            column = getattr(model, field)
            conditions.append(or_(column.is_(None), column.in_(select(parent.id).where(parent.client_id.in_(mine)))))
    return conditions
