import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from geoalchemy2 import Geography
from geoalchemy2.elements import WKTElement
from sqlalchemy import cast, func, select

from app.api.access import authorize_links
from app.api.crud import audit, flush_or_409, paginate
from app.api.deps import SessionDep, require_permission
from app.core.enums import ListingType, PropertyStatus, PropertyType
from app.core.schemas import GeoPoint, Page
from app.modules.properties.models import Property
from app.modules.properties.schemas import PropertyCreate, PropertyRead, PropertyUpdate
from app.modules.users.models import User

router = APIRouter()


def point(p: GeoPoint | dict | None) -> WKTElement | None:
    if p is None:
        return None
    p = GeoPoint.model_validate(p)
    return WKTElement(f"POINT({p.longitude} {p.latitude})", srid=4326)


async def _get(session, property_id: uuid.UUID, *, lock: bool = False) -> Property:
    obj = await session.get(Property, property_id, with_for_update=True if lock else None)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return obj


def _check_can_edit(obj: Property, user: User) -> None:
    # Listings are visible agency-wide; only the assigned agent or read_all holders edit them.
    if obj.assigned_agent_id != user.id and not user.has_permission("properties:read_all"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the assigned agent can edit this property")


@router.get("", response_model=Page[PropertyRead])
async def list_properties(
    session: SessionDep,
    _: User = Depends(require_permission("properties:read")),
    listing_type: ListingType | None = None,
    property_type: PropertyType | None = None,
    status_: PropertyStatus | None = Query(None, alias="status"),
    city: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    min_bedrooms: int | None = None,
    near_lat: float | None = Query(None, ge=-90, le=90),
    near_lng: float | None = Query(None, ge=-180, le=180),
    radius_m: int = Query(2000, ge=50, le=50000),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    q = select(Property)
    for column, value in (
        (Property.listing_type, listing_type), (Property.property_type, property_type),
        (Property.status, status_), (Property.city, city),
    ):
        if value is not None:
            q = q.where(column == value)
    # Price filters apply to sale_price; rentals have separate deposit/rent terms.
    if min_price is not None:
        q = q.where(Property.sale_price >= min_price)
    if max_price is not None:
        q = q.where(Property.sale_price <= max_price)
    if min_bedrooms is not None:
        q = q.where(Property.bedrooms >= min_bedrooms)
    if near_lat is not None and near_lng is not None:
        origin = cast(func.ST_SetSRID(func.ST_MakePoint(near_lng, near_lat), 4326), Geography)
        q = q.where(func.ST_DWithin(Property.location, origin, radius_m))
    return await paginate(session, q, Property.created_at, limit, offset)


@router.post("", response_model=PropertyRead, status_code=201)
async def create_property(
    payload: PropertyCreate, session: SessionDep, user: User = Depends(require_permission("properties:write"))
):
    data = payload.model_dump()
    data["location"] = point(data["location"])
    if not user.has_permission("properties:read_all") or data["assigned_agent_id"] is None:
        data["assigned_agent_id"] = user.id
    await authorize_links(session, user, {"owner_client_id": data["owner_client_id"]})
    obj = Property(**data)
    session.add(obj)
    await flush_or_409(session)
    await session.refresh(obj)
    audit(session, user, "create", obj, payload.model_dump(mode="json"))
    return obj


@router.get("/{property_id}", response_model=PropertyRead)
async def get_property(
    property_id: uuid.UUID, session: SessionDep, _: User = Depends(require_permission("properties:read"))
):
    return await _get(session, property_id)


@router.patch("/{property_id}", response_model=PropertyRead)
async def update_property(
    property_id: uuid.UUID, payload: PropertyUpdate, session: SessionDep,
    user: User = Depends(require_permission("properties:write")),
):
    obj = await _get(session, property_id, lock=True)
    _check_can_edit(obj, user)
    data = payload.model_dump(exclude_unset=True)
    if not user.has_permission("properties:read_all"):
        data.pop("assigned_agent_id", None)  # reassignment requires read_all
    if data.get("owner_client_id", obj.owner_client_id) != obj.owner_client_id:
        await authorize_links(
            session, user, {"owner_client_id": obj.owner_client_id}, check_consistency=False
        )
        await authorize_links(session, user, {"owner_client_id": data["owner_client_id"]})
    if "location" in data:
        data["location"] = point(data["location"])
    for key, value in data.items():
        setattr(obj, key, value)
    await flush_or_409(session)  # DB check constraints enforce sale/rent terms
    await session.refresh(obj)
    audit(session, user, "update", obj, payload.model_dump(mode="json", exclude_unset=True))
    return obj
