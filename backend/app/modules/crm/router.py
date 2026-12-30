
"""Customer 360 profile, requirements and property matching."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api.access import can_access, require_access
from app.api.crud import audit, flush_or_409
from app.api.deps import SessionDep, require_permission
from app.core.enums import TaskStatus
from app.modules.activities.models import Activity
from app.modules.activities.router import ActivityRead
from app.modules.clients.models import Client, ClientRequirement
from app.modules.clients.schemas import (
    ClientRead,
    RequirementCreate,
    RequirementRead,
)
from app.modules.leads.models import Lead
from app.modules.leads.router import LeadRead
from app.modules.properties.matching import match_properties
from app.modules.properties.router import point
from app.modules.properties.schemas import PropertyRead
from app.modules.tasks.models import Task
from app.modules.tasks.router import TaskRead
from app.modules.users.models import User

router = APIRouter()

Reader = Depends(require_permission("crm:read"))


class ClientProfile(BaseModel):
    client: ClientRead
    requirements: list[RequirementRead]
    leads: list[LeadRead]
    activities: list[ActivityRead]
    open_tasks: list[TaskRead]


class MatchRead(BaseModel):
    property: PropertyRead
    score: int
    reasons: list[str]
    amenities: list[str] = []


class RequirementActiveUpdate(BaseModel):
    is_active: bool


async def _client_or_404(
    session,
    client_id: uuid.UUID,
    user: User,
) -> Client:
    client = await session.get(Client, client_id)

    if client is None or not can_access(user, client):
        raise HTTPException(404, "Not found")

    return client


async def _requirement_for_write(
    session,
    requirement_id: uuid.UUID,
    user: User,
) -> ClientRequirement:
    requirement = await session.get(
        ClientRequirement,
        requirement_id,
    )

    if requirement is None:
        raise HTTPException(404, "Not found")

    await require_access(
        session,
        user,
        Client,
        requirement.client_id,
    )

    return requirement


@router.get(
    "/clients/{client_id}/profile",
    response_model=ClientProfile,
)
async def client_profile(
    client_id: uuid.UUID,
    session: SessionDep,
    user: User = Reader,
):
    client = await _client_or_404(
        session,
        client_id,
        user,
    )

    async def rows(model, *where, order=None, limit=50):
        query = (
            select(model)
            .where(*where)
            .order_by((order or model.created_at).desc())
            .limit(limit)
        )

        return list(await session.scalars(query))

    def visible(resource: str, owner) -> list:
        if (
            client.assigned_agent_id == user.id
            or user.has_permission(f"{resource}:read_all")
        ):
            return []

        return [owner == user.id]

    return ClientProfile.model_validate(
        {
            "client": client,
            "requirements": await rows(
                ClientRequirement,
                ClientRequirement.client_id == client_id,
            ),
            "leads": await rows(
                Lead,
                Lead.client_id == client_id,
                *visible("leads", Lead.assigned_agent_id),
            ),
            "activities": await rows(
                Activity,
                Activity.client_id == client_id,
                *visible("activities", Activity.user_id),
                order=Activity.occurred_at,
                limit=20,
            ),
            "open_tasks": await rows(
                Task,
                Task.client_id == client_id,
                Task.status.in_(
                    [
                        TaskStatus.TODO,
                        TaskStatus.IN_PROGRESS,
                    ]
                ),
                *visible("tasks", Task.assignee_id),
            ),
        },
        from_attributes=True,
    )


@router.post(
    "/clients/{client_id}/requirements",
    response_model=RequirementRead,
    status_code=201,
)
async def add_requirement(
    client_id: uuid.UUID,
    payload: RequirementCreate,
    session: SessionDep,
    user: User = Depends(require_permission("crm:write")),
):
    await require_access(
        session,
        user,
        Client,
        client_id,
    )

    data = payload.model_dump()

    if data.get("center") is not None:
        data["center"] = point(data["center"])

    requirement = ClientRequirement(
        client_id=client_id,
        **data,
    )

    session.add(requirement)

    await flush_or_409(session)
    await session.refresh(requirement)

    audit(session, user, "create", requirement)

    return requirement


@router.put(
    "/requirements/{requirement_id}",
    response_model=RequirementRead,
)
async def update_requirement(
    requirement_id: uuid.UUID,
    payload: RequirementCreate,
    session: SessionDep,
    user: User = Depends(require_permission("crm:write")),
):
    requirement = await _requirement_for_write(
        session,
        requirement_id,
        user,
    )

    # Only update fields actually provided by the client.
    data = payload.model_dump(exclude_unset=True)

    # Preserve existing coordinates when center is omitted.
    if "center" in data and data["center"] is not None:
        data["center"] = point(data["center"])

    for field, value in data.items():
        setattr(requirement, field, value)

    await flush_or_409(session)
    await session.refresh(requirement)

    audit(session, user, "update", requirement)

    return requirement


@router.patch(
    "/requirements/{requirement_id}/active",
    response_model=RequirementRead,
)
async def set_requirement_active(
    requirement_id: uuid.UUID,
    payload: RequirementActiveUpdate,
    session: SessionDep,
    user: User = Depends(require_permission("crm:write")),
):
    requirement = await _requirement_for_write(
        session,
        requirement_id,
        user,
    )

    requirement.is_active = payload.is_active

    await flush_or_409(session)
    await session.refresh(requirement)

    audit(session, user, "update", requirement)

    return requirement


@router.get(
    "/requirements/{requirement_id}/matches",
    response_model=list[MatchRead],
)
async def requirement_matches(
    requirement_id: uuid.UUID,
    session: SessionDep,
    user: User = Reader,
    limit: int = Query(10, ge=1, le=50),
):
    requirement = await session.get(
        ClientRequirement,
        requirement_id,
    )

    if requirement is None:
        raise HTTPException(404, "Not found")

    await _client_or_404(
        session,
        requirement.client_id,
        user,
    )

    # Inactive requirements must not generate property suggestions.
    if not requirement.is_active:
        raise HTTPException(
            status_code=409,
            detail="Requirement is inactive",
        )

    matches = await match_properties(
        session,
        requirement,
        limit,
    )

    return [
        MatchRead(
            property=PropertyRead.model_validate(match.property),
            score=match.score,
            reasons=match.reasons,
            amenities=match.amenities,
        )
        for match in matches
    ]
