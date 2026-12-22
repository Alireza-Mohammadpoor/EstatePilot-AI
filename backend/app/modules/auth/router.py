import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.core.security import InvalidTokenError, create_token, decode_token, hash_password, verify_password
from app.modules.users.models import User
from app.modules.users.schemas import MeRead

router = APIRouter()
# Constant dummy hash so unknown emails take as long as wrong passwords.
_DUMMY_HASH = hash_password(uuid.uuid4().hex)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


def _tokens(user: User) -> TokenPair:
    return TokenPair(
        access_token=create_token(user.id, "access"), refresh_token=create_token(user.id, "refresh")
    )


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, session: SessionDep):
    # TODO before production: rate limiting / lockout on repeated failures.
    user = await session.scalar(select(User).where(User.email == payload.email.lower()))
    valid = verify_password(payload.password, user.hashed_password if user else _DUMMY_HASH)
    if user is None or not valid or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    user.last_login_at = datetime.now(UTC)
    return _tokens(user)


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest, session: SessionDep):
    # Stateless refresh tokens; add a revocation table before production.
    try:
        user_id = uuid.UUID(decode_token(payload.refresh_token, "refresh")["sub"])
    except (InvalidTokenError, ValueError, KeyError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token") from exc
    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    return _tokens(user)


@router.get("/me", response_model=MeRead)
async def me(user: CurrentUser):
    permissions = user.permission_set
    if user.is_superuser:
        from app.core.permissions import ALL_PERMISSIONS
        permissions = set(ALL_PERMISSIONS)
    return MeRead(
        id=user.id, email=user.email, full_name=user.full_name,
        roles=user.role_names, permissions=sorted(permissions),
    )
