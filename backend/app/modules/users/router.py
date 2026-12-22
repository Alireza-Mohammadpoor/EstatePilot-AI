import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.crud import audit, flush_or_409
from app.api.deps import SessionDep, require_permission
from app.core.security import hash_password
from app.modules.users.models import Role, User
from app.modules.users.schemas import UserCreate, UserRead, UserUpdate

router = APIRouter()


async def _roles(session, names: list[str]) -> list[Role]:
    roles = list(await session.scalars(select(Role).where(Role.name.in_(names))))
    if len(roles) != len(set(names)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown role (run scripts.seed)")
    return roles


@router.get("", response_model=list[UserRead])
async def list_users(session: SessionDep, _: User = Depends(require_permission("users:read"))):
    return list(await session.scalars(select(User).order_by(User.full_name)))


@router.post("", response_model=UserRead, status_code=201)
async def create_user(
    payload: UserCreate, session: SessionDep, actor: User = Depends(require_permission("users:manage"))
):
    user = User(
        email=payload.email.lower(), full_name=payload.full_name,
        hashed_password=hash_password(payload.password), roles=await _roles(session, payload.roles),
    )
    session.add(user)
    await flush_or_409(session)
    audit(session, actor, "create", user, {"email": user.email, "roles": payload.roles})
    return user


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: uuid.UUID, payload: UserUpdate, session: SessionDep,
    actor: User = Depends(require_permission("users:manage")),
):
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.roles is not None:
        user.roles = await _roles(session, payload.roles)
    await flush_or_409(session)
    audit(session, actor, "update", user, payload.model_dump(exclude_unset=True))
    return user
