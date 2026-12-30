"""Parameterised search over available listings. The LLM never writes SQL."""

import uuid

from sqlalchemy import and_, false, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ListingType, PropertyStatus
from app.modules.assistant.criteria import jalali_year
from app.modules.properties.models import Property, PropertyFeature
from app.utils.text import normalize_persian, to_ascii_digits

_FROM, _TO = "يكۀة", "یکهه"


def fold(value: str) -> str:
    """Comparable form of a place name: unified letters, no spaces or half-spaces."""
    value = normalize_persian(value).translate(str.maketrans(_FROM, _TO))
    return value.replace("\u200c", "").replace(" ", "")


def _folded(column):
    return func.replace(func.replace(func.translate(column, _FROM, _TO), "\u200c", ""), " ", "")


def _money_filters(criteria: dict) -> list:
    if criteria["transaction"] == ListingType.SALE:
        columns = {"price": Property.sale_price}
    else:  # a rental may have only a deposit or only a rent
        columns = {
            "deposit": func.coalesce(Property.deposit_amount, 0),
            "rent": func.coalesce(Property.monthly_rent, 0),
        }
    currency = criteria.get("currency", "IRT")
    has_budget = any(f"{end}_{kind}" in criteria for end in ("min", "max") for kind in columns)
    if "currency" not in criteria and not has_budget:
        return []
    # Toman budgets also match listings recorded in rials; no other currencies are ever converted.
    pairs = (("IRT", 1), ("IRR", 10)) if currency == "IRT" else ((currency, 1),)
    per_currency = []
    for code, factor in pairs:
        conditions = [Property.currency == code]
        for kind, column in columns.items():
            if (low := criteria.get(f"min_{kind}")) is not None:
                conditions.append(column >= low * factor)
            if (high := criteria.get(f"max_{kind}")) is not None:
                conditions.append(column <= high * factor)
        per_currency.append(and_(*conditions))
    return [or_(*per_currency)]


def build_query(criteria: dict):
    query = select(Property.id).where(
        Property.status == PropertyStatus.AVAILABLE,
        Property.listing_type == criteria["transaction"],
        *_money_filters(criteria),
    )
    if city := criteria.get("city"):
        query = query.where(_folded(Property.city) == fold(city))
    if districts := criteria.get("districts"):
        query = query.where(
            or_(false(), *[_folded(Property.district).contains(fold(d), autoescape=True) for d in districts if fold(d)])
        )
    if types := criteria.get("property_types"):
        query = query.where(Property.property_type.in_(types))
    bounds = (
        ("min_area", Property.area_sqm, True), ("max_area", Property.area_sqm, False),
        ("min_bedrooms", Property.bedrooms, True), ("min_bathrooms", Property.bathrooms, True),
        ("min_floor", Property.floor, True), ("max_floor", Property.floor, False),
    )
    for key, column, is_minimum in bounds:
        if (value := criteria.get(key)) is not None:
            query = query.where(column >= value if is_minimum else column <= value)
    if (age := criteria.get("max_building_age")) is not None:
        query = query.where(Property.build_year_jalali >= jalali_year() - age)
    if criteria.get("parking"):
        query = query.where(Property.parking_spaces > 0)
    if criteria.get("elevator"):
        query = query.where(Property.has_elevator)
    if criteria.get("storage"):
        query = query.where(Property.has_storage)
    for feature in criteria.get("features", []):
        query = query.where(
            select(PropertyFeature.id)
            .where(PropertyFeature.property_id == Property.id, PropertyFeature.key == feature)
            .exists()
        )
    price = func.coalesce(Property.sale_price, Property.deposit_amount, Property.monthly_rent)
    return query.order_by(price, Property.created_at.desc(), Property.id)


async def search(
    session: AsyncSession, criteria: dict, *, exclude: list[str], limit: int
) -> tuple[list[uuid.UUID], int]:
    """One page of matches not yet shown, and how many unseen matches there are. Paginated in SQL."""
    query = build_query(criteria)
    if exclude:
        query = query.where(Property.id.not_in([uuid.UUID(i) for i in exclude]))
    total = await session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return list(await session.scalars(query.limit(limit))), total or 0


async def find_by_code(session: AsyncSession, code: str) -> Property | None:
    wanted = to_ascii_digits(code).strip().lower()
    return await session.scalar(
        select(Property).where(func.lower(Property.code) == wanted, Property.status == PropertyStatus.AVAILABLE)
    )


async def vocabulary(session: AsyncSession) -> dict:
    """Place names and feature keys that actually exist, so the LLM can match spellings."""
    places = await session.execute(
        select(Property.city, Property.district).where(Property.status == PropertyStatus.AVAILABLE)
        .distinct().limit(300)
    )
    locations: dict[str, list[str]] = {}
    for city, district in places:
        locations.setdefault(city, [])
        if district:
            locations[city].append(district)
    features = list(await session.scalars(select(PropertyFeature.key).distinct().limit(60)))
    return {"known_locations": locations, "feature_keys": features}
