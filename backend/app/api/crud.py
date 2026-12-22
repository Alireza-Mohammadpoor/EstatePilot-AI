"""Small generic CRUD router with RBAC, pagination, filtering, agent scoping and audit logging.

Note: do not add `from __future__ import annotations` here; FastAPI needs the closure-local
schema classes as real objects.
"""

import uuid
from collections.abc import Callable, Sequence
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import SessionDep, require_permission
from app.core.schemas import Page
from app.modules.audit.models import AuditLog
from app.modules.users.models import User


def audit(session: AsyncSession, user: User, action: str, obj: Any, changes: dict | None = None) -> None:
    session.add(AuditLog(
        user_id=user.id, action=action, entity_type=obj.__tablename__, entity_id=obj.id, changes=changes
    ))


async def flush_or_409(session: AsyncSession) -> None:
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Conflicts with existing data or a constraint") from exc


async def paginate(session: AsyncSession, query, order_column, limit: int, offset: int) -> dict:
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(query.order_by(order_column.desc()).limit(limit).offset(offset))
    return {"items": list(rows), "total": total or 0, "limit": limit, "offset": offset}


def make_crud_router(
    *,
    model: type,
    resource: str,
    read_schema: type[BaseModel],
    create_schema: type[BaseModel],
    update_schema: type[BaseModel],
    filter_fields: Sequence[str] = (),
    search_fields: Sequence[str] = (),
    scope_field: str | None = None,
    before_create: Callable[[dict, User], dict] | None = None,
    before_update: Callable[[Any, dict, User], dict] | None = None,
    delete: bool = False,
) -> APIRouter:
    """`scope_field`: users without `<resource>:read_all` only see rows where it equals their id."""
    router = APIRouter()
    reader = require_permission(f"{resource}:read")
    writer = require_permission(f"{resource}:write")

    def scoped(query, user: User):
        if scope_field and not user.has_permission(f"{resource}:read_all"):
            query = query.where(getattr(model, scope_field) == user.id)
        return query

    async def get_or_404(session: AsyncSession, item_id: uuid.UUID, user: User):
        obj = await session.scalar(scoped(select(model).where(model.id == item_id), user))
        if obj is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
        return obj

    @router.get("", response_model=Page[read_schema])
    async def list_items(
        request: Request,
        session: SessionDep,
        user: User = Depends(reader),
        q: str | None = None,
        limit: int = Query(25, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ):
        query = scoped(select(model), user)
        for name in filter_fields:
            value = request.query_params.get(name)
            if value:
                query = query.where(getattr(model, name) == value)
        if q and search_fields:
            query = query.where(or_(*(getattr(model, f).ilike(f"%{q}%") for f in search_fields)))
        try:
            return await paginate(session, query, model.created_at, limit, offset)
        except (DBAPIError, LookupError, ValueError) as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid filter value") from exc

    @router.post("", response_model=read_schema, status_code=status.HTTP_201_CREATED)
    async def create_item(payload: create_schema, session: SessionDep, user: User = Depends(writer)):
        data = payload.model_dump()
        # Users who cannot see everyone's records always own what they create.
        if scope_field and not user.has_permission(f"{resource}:read_all"):
            data[scope_field] = user.id
        if before_create:
            data = before_create(data, user)
        obj = model(**data)
        session.add(obj)
        await flush_or_409(session)
        await session.refresh(obj)
        audit(session, user, "create", obj, payload.model_dump(mode="json"))
        return obj

    @router.get("/{item_id}", response_model=read_schema)
    async def get_item(item_id: uuid.UUID, session: SessionDep, user: User = Depends(reader)):
        return await get_or_404(session, item_id, user)

    @router.patch("/{item_id}", response_model=read_schema)
    async def update_item(
        item_id: uuid.UUID, payload: update_schema, session: SessionDep, user: User = Depends(writer)
    ):
        obj = await get_or_404(session, item_id, user)
        data = payload.model_dump(exclude_unset=True)
        if scope_field and not user.has_permission(f"{resource}:read_all"):
            data.pop(scope_field, None)  # reassignment requires read_all
        if before_update:
            data = before_update(obj, data, user)
        for key, value in data.items():
            setattr(obj, key, value)
        await flush_or_409(session)
        await session.refresh(obj)
        audit(session, user, "update", obj, payload.model_dump(mode="json", exclude_unset=True))
        return obj

    if delete:
        @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
        async def delete_item(
            item_id: uuid.UUID, session: SessionDep,
            user: User = Depends(require_permission(f"{resource}:delete")),
        ):
            obj = await get_or_404(session, item_id, user)
            audit(session, user, "delete", obj)
            await session.delete(obj)
            await flush_or_409(session)

    return router
