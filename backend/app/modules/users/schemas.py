from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.core.schemas import ORMModel


class MeRead(BaseModel):
    id: UUID
    email: str
    full_name: str
    roles: list[str]
    permissions: list[str]


class UserRead(ORMModel):
    id: UUID
    email: str
    full_name: str
    phone: str | None
    is_active: bool
    role_names: list[str]


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=10, max_length=72)
    roles: list[str] = Field(default_factory=lambda: ["agent"])


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    is_active: bool | None = None
    roles: list[str] | None = None
