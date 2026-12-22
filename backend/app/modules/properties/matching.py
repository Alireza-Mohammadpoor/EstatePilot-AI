"""Deterministic property matching: SQL hard filters on the source of truth, then a transparent score."""

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ListingType, PropertyStatus
from app.modules.clients.models import ClientRequirement
from app.modules.properties.models import Property, PropertyFeature
from app.utils.text import normalize_persian


@dataclass
class Match:
    property: Property
    score: int
    reasons: list[str] = field(default_factory=list)


def score_property(req: ClientRequirement, prop: Property, features: set[str]) -> tuple[int, list[str]]:
    """Base 50 for passing the hard filters, plus soft preferences. Result is 0-100."""
    score, reasons = 50, []
    if req.districts:
        wanted = {normalize_persian(d) for d in req.districts}
        if prop.district and normalize_persian(prop.district) in wanted:
            score += 25
            reasons.append("district")
    wanted_features = set(req.must_have_features or [])
    if wanted_features:
        hit = wanted_features & features
        score += round(15 * len(hit) / len(wanted_features))
        if hit:
            reasons.append("features:" + ",".join(sorted(hit)))
    if req.listing_type == ListingType.SALE and req.max_price and prop.sale_price is not None:
        if prop.sale_price <= req.max_price * 9 / 10:
            score += 10
            reasons.append("under_budget")
    return min(score, 100), reasons


def build_query(req: ClientRequirement):
    q = select(Property).where(
        Property.status == PropertyStatus.AVAILABLE,
        Property.listing_type == req.listing_type,
        Property.currency == req.currency,
    )
    bounds = [(Property.area_sqm, req.min_area_sqm, req.max_area_sqm)]
    if req.listing_type == ListingType.SALE:
        bounds.append((Property.sale_price, req.min_price, req.max_price))
    else:
        bounds.append((Property.deposit_amount, req.min_deposit, req.max_deposit))
        bounds.append((Property.monthly_rent, req.min_monthly_rent, req.max_monthly_rent))
    for column, low, high in bounds:
        if low is not None:
            q = q.where(column >= low)
        if high is not None:
            q = q.where(column <= high)
    if req.min_bedrooms is not None:
        q = q.where(Property.bedrooms >= req.min_bedrooms)
    if req.property_types:
        q = q.where(Property.property_type.in_(req.property_types))
    if req.cities:
        q = q.where(Property.city.in_(req.cities))
    if req.center is not None and req.radius_m:
        q = q.where(func.ST_DWithin(Property.location, req.center, req.radius_m))
    return q


async def match_properties(session: AsyncSession, req: ClientRequirement, limit: int = 10) -> list[Match]:
    candidates = list(await session.scalars(build_query(req).order_by(Property.created_at.desc()).limit(200)))
    features: dict = {}
    if candidates:
        rows = await session.execute(
            select(PropertyFeature.property_id, PropertyFeature.key).where(
                PropertyFeature.property_id.in_([p.id for p in candidates])
            )
        )
        for property_id, key in rows:
            features.setdefault(property_id, set()).add(key)
    matches = [Match(p, *score_property(req, p, features.get(p.id, set()))) for p in candidates]
    return sorted(matches, key=lambda m: m.score, reverse=True)[:limit]
