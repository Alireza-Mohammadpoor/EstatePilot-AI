from copy import copy
from datetime import datetime
from typing import Any, Generic, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, create_model

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ReadModel(ORMModel):
    id: UUID
    created_at: datetime
    updated_at: datetime


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class GeoPoint(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


def partial(model: type[BaseModel], name: str) -> type[BaseModel]:
    """Derive a PATCH schema: every field optional, constraints preserved."""
    fields: dict[str, Any] = {}
    for field_name, field in model.model_fields.items():
        info = copy(field)
        info.default = None
        info.default_factory = None
        fields[field_name] = (Optional[field.annotation], info)
    return create_model(name, **fields)
