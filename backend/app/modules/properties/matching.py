# """Deterministic property matching.

# Hard filters select eligible properties. Soft preferences rank the results.
# Native property amenities and PropertyFeature keys are both supported.
# """

# from dataclasses import dataclass, field
# from decimal import Decimal

# from sqlalchemy import func, select
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.core.enums import ListingType, PropertyStatus
# from app.modules.clients.models import ClientRequirement
# from app.modules.properties.models import Property, PropertyFeature
# from app.utils.text import normalize_persian


# @dataclass
# class Match:
#     property: Property
#     score: int
#     reasons: list[str] = field(default_factory=list)


# _FEATURE_ALIASES = {
#     "parking": "parking",
#     "car parking": "parking",
#     "پارکینگ": "parking",
#     "elevator": "elevator",
#     "lift": "elevator",
#     "آسانسور": "elevator",
#     "storage": "storage",
#     "store room": "storage",
#     "انباری": "storage",
# }


# def normalize_value(value: str | None) -> str:
#     """Normalize Persian/Arabic letters, whitespace and casing."""
#     if not value:
#         return ""

#     normalized = normalize_persian(value.strip()).casefold()
#     return "".join(normalized.split()).replace("\u200c", "")


# def canonical_feature(value: str | None) -> str:
#     normalized = normalize_value(value)
#     return _FEATURE_ALIASES.get(normalized, normalized)


# def normalize_features(values: set[str] | list[str]) -> set[str]:
#     return {
#         canonical_feature(value)
#         for value in values
#         if value and canonical_feature(value)
#     }


# def property_native_features(prop: Property) -> set[str]:
#     features: set[str] = set()

#     if (prop.parking_spaces or 0) > 0:
#         features.add("parking")

#     if prop.has_elevator:
#         features.add("elevator")

#     if prop.has_storage:
#         features.add("storage")

#     return features


# def score_property(
#     req: ClientRequirement,
#     prop: Property,
#     features: set[str],
# ) -> tuple[int, list[str]]:
#     """Score an eligible property from 50 to 100."""

#     score = 50
#     reasons: list[str] = []

#     # City preference.
#     wanted_cities = {
#         normalize_value(city)
#         for city in (req.cities or [])
#         if city
#     }

#     if wanted_cities and normalize_value(prop.city) in wanted_cities:
#         score += 15
#         reasons.append("city")

#     # District preference.
#     wanted_districts = {
#         normalize_value(district)
#         for district in (req.districts or [])
#         if district
#     }

#     if (
#         wanted_districts
#         and normalize_value(prop.district) in wanted_districts
#     ):
#         score += 15
#         reasons.append("district")

#     # Native amenities + custom PropertyFeature records.
#     wanted_features = normalize_features(
#         set(req.must_have_features or [])
#     )

#     actual_features = normalize_features(features)
#     actual_features.update(property_native_features(prop))

#     if wanted_features:
#         matched_features = wanted_features & actual_features

#         score += round(
#             15 * len(matched_features) / len(wanted_features)
#         )

#         if matched_features:
#             reasons.append(
#                 "features:" + ",".join(sorted(matched_features))
#             )

#     # Financial preference.
#     if req.listing_type == ListingType.SALE:
#         if (
#             req.max_price is not None
#             and prop.sale_price is not None
#             and req.max_price > 0
#             and prop.sale_price <= req.max_price * Decimal("0.90")
#         ):
#             score += 5
#             reasons.append("under_budget")

#     elif req.listing_type == ListingType.RENT:
#         if (
#             req.max_monthly_rent is not None
#             and prop.monthly_rent is not None
#             and req.max_monthly_rent > 0
#             and prop.monthly_rent
#             <= req.max_monthly_rent * Decimal("0.90")
#         ):
#             score += 5
#             reasons.append("monthly_rent_under_budget")

#         elif (
#             req.max_deposit is not None
#             and prop.deposit_amount is not None
#             and req.max_deposit > 0
#             and prop.deposit_amount
#             <= req.max_deposit * Decimal("0.90")
#         ):
#             score += 5
#             reasons.append("deposit_under_budget")

#     return min(score, 100), reasons


# def build_query(req: ClientRequirement):
#     """Build SQL hard filters for eligible properties."""

#     query = select(Property).where(
#         Property.status == PropertyStatus.AVAILABLE,
#         Property.listing_type == req.listing_type,
#         Property.currency == req.currency,
#     )

#     if req.min_area_sqm is not None:
#         query = query.where(
#             Property.area_sqm >= req.min_area_sqm
#         )

#     if req.max_area_sqm is not None:
#         query = query.where(
#             Property.area_sqm <= req.max_area_sqm
#         )

#     if req.listing_type == ListingType.SALE:
#         if req.min_price is not None:
#             query = query.where(
#                 Property.sale_price >= req.min_price
#             )

#         if req.max_price is not None:
#             query = query.where(
#                 Property.sale_price <= req.max_price
#             )

#     elif req.listing_type == ListingType.RENT:
#         if req.min_deposit is not None:
#             query = query.where(
#                 Property.deposit_amount >= req.min_deposit
#             )

#         if req.max_deposit is not None:
#             query = query.where(
#                 Property.deposit_amount <= req.max_deposit
#             )

#         if req.min_monthly_rent is not None:
#             query = query.where(
#                 Property.monthly_rent >= req.min_monthly_rent
#             )

#         if req.max_monthly_rent is not None:
#             query = query.where(
#                 Property.monthly_rent <= req.max_monthly_rent
#             )

#     if req.min_bedrooms is not None:
#         query = query.where(
#             Property.bedrooms >= req.min_bedrooms
#         )

#     if req.property_types:
#         query = query.where(
#             Property.property_type.in_(req.property_types)
#         )

#     # Geographic radius.
#     if req.center is not None and req.radius_m is not None:
#         query = query.where(
#             Property.location.is_not(None),
#             func.ST_DWithin(
#                 Property.location,
#                 req.center,
#                 req.radius_m,
#             ),
#         )

#     return query


# async def match_properties(
#     session: AsyncSession,
#     req: ClientRequirement,
#     limit: int = 10,
# ) -> list[Match]:
#     """Find eligible properties and rank them by matching score."""

#     if limit < 1:
#         return []

#     query = build_query(req).order_by(
#         Property.created_at.desc()
#     )

#     candidates = list(await session.scalars(query))

#     # City is a hard matching constraint, normalized in Python to support
#     # Persian spelling variants.
#     wanted_cities = {
#         normalize_value(city)
#         for city in (req.cities or [])
#         if city
#     }

#     if wanted_cities:
#         candidates = [
#             prop
#             for prop in candidates
#             if normalize_value(prop.city) in wanted_cities
#         ]

#     if not candidates:
#         return []

#     # Load all custom feature keys in one query.
#     feature_rows = await session.execute(
#         select(
#             PropertyFeature.property_id,
#             PropertyFeature.key,
#         ).where(
#             PropertyFeature.property_id.in_(
#                 [prop.id for prop in candidates]
#             )
#         )
#     )

#     features_by_property: dict = {}

#     for property_id, key in feature_rows:
#         features_by_property.setdefault(
#             property_id,
#             set(),
#         ).add(key)

#     matches: list[Match] = []

#     for prop in candidates:
#         score, reasons = score_property(
#             req,
#             prop,
#             features_by_property.get(prop.id, set()),
#         )

#         matches.append(
#             Match(
#                 property=prop,
#                 score=score,
#                 reasons=reasons,
#             )
#         )

#     matches.sort(
#         key=lambda match: (
#             match.score,
#             match.property.created_at,
#         ),
#         reverse=True,
#     )

#     return matches[:limit]












"""Deterministic property matching.

Hard filters select eligible properties. Soft preferences rank the results.
Native property amenities and PropertyFeature keys are both supported.
IRT requirements can also match IRR listings using the 1 toman = 10 rial
conversion used by the assistant property search.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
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
    amenities: list[str] = field(default_factory=list)


_FEATURE_ALIASES = {
    "parking": "parking",
    "carparking": "parking",
    "car_parking": "parking",
    "پارکینگ": "parking",
    "elevator": "elevator",
    "lift": "elevator",
    "آسانسور": "elevator",
    "storage": "storage",
    "storageroom": "storage",
    "store_room": "storage",
    "انباری": "storage",
}


def normalize_value(value: str | None) -> str:
    """Normalize Persian/Arabic letters, whitespace and casing."""
    if not value:
        return ""

    normalized = normalize_persian(value.strip()).casefold()
    return "".join(normalized.split()).replace("\u200c", "")


def canonical_feature(value: str | None) -> str:
    normalized = normalize_value(value)
    return _FEATURE_ALIASES.get(normalized, normalized)


def normalize_features(values: set[str] | list[str]) -> set[str]:
    return {
        canonical_feature(value)
        for value in values
        if value and canonical_feature(value)
    }


def property_native_features(prop: Property) -> set[str]:
    features: set[str] = set()

    if (prop.parking_spaces or 0) > 0:
        features.add("parking")

    if prop.has_elevator:
        features.add("elevator")

    if prop.has_storage:
        features.add("storage")

    return features


def _currency_options(currency: str) -> tuple[tuple[str, Decimal], ...]:
    """Return listing currencies and multipliers in requirement currency."""
    if currency == "IRT":
        return (
            ("IRT", Decimal("1")),
            ("IRR", Decimal("10")),
        )

    if currency == "IRR":
        return (
            ("IRR", Decimal("1")),
            ("IRT", Decimal("0.1")),
        )

    return ((currency, Decimal("1")),)


def _money_conditions(
    req: ClientRequirement,
    listing_currency: str,
    factor: Decimal,
) -> list:
    """Build financial filters using requirement-currency values."""
    conditions = []

    if req.listing_type == ListingType.SALE:
        column = Property.sale_price
        minimum = req.min_price
        maximum = req.max_price
    else:
        deposit_column = Property.deposit_amount
        rent_column = Property.monthly_rent

        if req.min_deposit is not None:
            conditions.append(
                deposit_column >= req.min_deposit * factor
            )

        if req.max_deposit is not None:
            conditions.append(
                deposit_column <= req.max_deposit * factor
            )

        if req.min_monthly_rent is not None:
            conditions.append(
                rent_column >= req.min_monthly_rent * factor
            )

        if req.max_monthly_rent is not None:
            conditions.append(
                rent_column <= req.max_monthly_rent * factor
            )

        return conditions

    if minimum is not None:
        conditions.append(column >= minimum * factor)

    if maximum is not None:
        conditions.append(column <= maximum * factor)

    return conditions


def _money_filter(req: ClientRequirement):
    """Match listings with compatible currencies and financial limits."""
    branches = []

    for currency, factor in _currency_options(req.currency):
        conditions = [
            Property.currency == currency,
            *_money_conditions(req, currency, factor),
        ]
        branches.append(and_(*conditions))

    return or_(*branches)


def _to_requirement_currency(
    value: Decimal | int | float | None,
    listing_currency: str,
    requirement_currency: str,
) -> Decimal | None:
    if value is None:
        return None

    amount = Decimal(str(value))

    if requirement_currency == "IRT" and listing_currency == "IRR":
        return amount / Decimal("10")

    if requirement_currency == "IRR" and listing_currency == "IRT":
        return amount * Decimal("10")

    return amount


def score_property(
    req: ClientRequirement,
    prop: Property,
    features: set[str],
) -> tuple[int, list[str]]:
    """Score an eligible property from 50 to 100."""
    score = 50
    reasons: list[str] = []

    wanted_cities = {
        normalize_value(city)
        for city in (req.cities or [])
        if city
    }

    if wanted_cities and normalize_value(prop.city) in wanted_cities:
        score += 15
        reasons.append("city")

    wanted_districts = {
        normalize_value(district)
        for district in (req.districts or [])
        if district
    }

    if (
        wanted_districts
        and normalize_value(prop.district) in wanted_districts
    ):
        score += 15
        reasons.append("district")

    wanted_features = normalize_features(
        set(req.must_have_features or [])
    )

    actual_features = normalize_features(features)
    actual_features.update(property_native_features(prop))

    if wanted_features:
        matched_features = wanted_features & actual_features

        score += round(
            15 * len(matched_features) / len(wanted_features)
        )

        if matched_features:
            reasons.append(
                "features:" + ",".join(sorted(matched_features))
            )

    if req.listing_type == ListingType.SALE:
        price = _to_requirement_currency(
            prop.sale_price,
            prop.currency,
            req.currency,
        )

        if (
            req.max_price is not None
            and price is not None
            and req.max_price > 0
            and price <= req.max_price * Decimal("0.90")
        ):
            score += 5
            reasons.append("under_budget")

    elif req.listing_type == ListingType.RENT:
        monthly_rent = _to_requirement_currency(
            prop.monthly_rent,
            prop.currency,
            req.currency,
        )
        deposit = _to_requirement_currency(
            prop.deposit_amount,
            prop.currency,
            req.currency,
        )

        if (
            req.max_monthly_rent is not None
            and monthly_rent is not None
            and req.max_monthly_rent > 0
            and monthly_rent
            <= req.max_monthly_rent * Decimal("0.90")
        ):
            score += 5
            reasons.append("monthly_rent_under_budget")

        elif (
            req.max_deposit is not None
            and deposit is not None
            and req.max_deposit > 0
            and deposit
            <= req.max_deposit * Decimal("0.90")
        ):
            score += 5
            reasons.append("deposit_under_budget")

    return min(score, 100), reasons


def build_query(req: ClientRequirement):
    """Build SQL hard filters for eligible properties."""
    query = select(Property).where(
        Property.status == PropertyStatus.AVAILABLE,
        Property.listing_type == req.listing_type,
        _money_filter(req),
    )

    if req.min_area_sqm is not None:
        query = query.where(
            Property.area_sqm >= req.min_area_sqm
        )

    if req.max_area_sqm is not None:
        query = query.where(
            Property.area_sqm <= req.max_area_sqm
        )

    if req.min_bedrooms is not None:
        query = query.where(
            Property.bedrooms >= req.min_bedrooms
        )

    if req.property_types:
        query = query.where(
            Property.property_type.in_(req.property_types)
        )

    if req.center is not None and req.radius_m is not None:
        query = query.where(
            Property.location.is_not(None),
            func.ST_DWithin(
                Property.location,
                req.center,
                req.radius_m,
            ),
        )

    return query


async def match_properties(
    session: AsyncSession,
    req: ClientRequirement,
    limit: int = 10,
) -> list[Match]:
    """Find eligible properties and rank them by matching score."""
    if limit < 1:
        return []

    query = build_query(req).order_by(
        Property.created_at.desc()
    )

    candidates = list(await session.scalars(query))

    wanted_cities = {
        normalize_value(city)
        for city in (req.cities or [])
        if city
    }

    if wanted_cities:
        candidates = [
            prop
            for prop in candidates
            if normalize_value(prop.city) in wanted_cities
        ]

    if not candidates:
        return []

    feature_rows = await session.execute(
        select(
            PropertyFeature.property_id,
            PropertyFeature.key,
        ).where(
            PropertyFeature.property_id.in_(
                [prop.id for prop in candidates]
            )
        )
    )

    features_by_property: dict = {}

    for property_id, key in feature_rows:
        features_by_property.setdefault(
            property_id,
            set(),
        ).add(key)

    matches: list[Match] = []

    required_features = normalize_features(
        set(req.must_have_features or [])
    )

    for prop in candidates:
        actual_features = normalize_features(
            features_by_property.get(prop.id, set())
        )
        actual_features.update(property_native_features(prop))

        # Required features are hard constraints, not just score bonuses.
        if not required_features.issubset(actual_features):
            continue

        score, reasons = score_property(
            req,
            prop,
            actual_features,
        )

        matches.append(
            Match(
                property=prop,
                score=score,
                reasons=reasons,
                amenities=sorted(actual_features),
            )
        )

    matches.sort(
        key=lambda match: (
            match.score,
            match.property.created_at,
        ),
        reverse=True,
    )

    return matches[:limit]
