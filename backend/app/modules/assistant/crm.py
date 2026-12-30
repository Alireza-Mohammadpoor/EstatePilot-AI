# """Mirrors the assistant's search criteria into the existing CRM records."""

# from decimal import Decimal

# from sqlalchemy import select
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.core.enums import LeadStage, ListingType
# from app.modules.clients.models import Client, ClientRequirement
# from app.modules.leads.models import Lead

# MARKER = "telegram-assistant"  # the one requirement per client that the assistant maintains


# def _decimal(value) -> Decimal | None:
#     return None if value is None else Decimal(str(value))


# async def sync(session: AsyncSession, client: Client, criteria: dict) -> None:
#     """Staff-created requirements are never touched."""
#     requirement = await session.scalar(select(ClientRequirement).where(
#         ClientRequirement.client_id == client.id, ClientRequirement.notes == MARKER
#     ).limit(1))
#     if "transaction" not in criteria:
#         if requirement:
#             requirement.is_active = False
#         return
#     listing_type = ListingType(criteria["transaction"])
#     if requirement is None:
#         requirement = ClientRequirement(client_id=client.id, notes=MARKER, listing_type=listing_type)
#         session.add(requirement)
#     requirement.listing_type = listing_type
#     requirement.is_active = True
#     requirement.currency = criteria.get("currency", "IRT")
#     requirement.property_types = list(criteria.get("property_types", []))
#     for column, key in (
#         ("min_price", "min_price"), ("max_price", "max_price"), ("min_deposit", "min_deposit"),
#         ("max_deposit", "max_deposit"), ("min_monthly_rent", "min_rent"), ("max_monthly_rent", "max_rent"),
#         ("min_area_sqm", "min_area"), ("max_area_sqm", "max_area"),
#     ):
#         setattr(requirement, column, _decimal(criteria.get(key)))
#     requirement.min_bedrooms = criteria.get("min_bedrooms")
#     requirement.cities = [criteria["city"]] if criteria.get("city") else []
#     requirement.districts = list(criteria.get("districts", []))
#     amenities = [k for k in ("parking", "elevator", "storage") if criteria.get(k)]
#     requirement.must_have_features = [*amenities, *(f[:64] for f in criteria.get("features", []))]

#     role = "buyer" if listing_type == ListingType.SALE else "tenant"
#     if role not in (client.client_types or []):
#         client.client_types = [*(client.client_types or []), role]
#     lead = await session.scalar(
#         select(Lead).where(Lead.client_id == client.id, Lead.stage.not_in([LeadStage.WON, LeadStage.LOST]))
#         .order_by(Lead.created_at.desc()).limit(1)
#     )
#     if lead:
#         lead.interested_listing_type = listing_type
#         budget = criteria.get("max_price" if listing_type == ListingType.SALE else "max_deposit")
#         lead.budget_max = _decimal(budget)
#         lead.currency = requirement.currency










"""Synchronize Telegram assistant criteria with CRM records.

Only the assistant-owned requirement is updated.
Staff-created requirements and leads are preserved.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import LeadStage, ListingType
from app.modules.clients.models import Client, ClientRequirement
from app.modules.leads.models import Lead

MARKER = "telegram-assistant"


def _decimal(value) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def _string_list(values, *, max_length: int = 64) -> list[str]:
    """Normalize a list of non-empty strings."""
    if not isinstance(values, (list, tuple, set)):
        return []

    result = []
    seen = set()

    for value in values:
        if not isinstance(value, str):
            continue

        value = value.strip()[:max_length]

        if value and value not in seen:
            result.append(value)
            seen.add(value)

    return result


async def sync(
    session: AsyncSession,
    client: Client,
    criteria: dict,
) -> None:
    """Mirror assistant criteria into one assistant-owned CRM requirement."""

    requirement = await session.scalar(
        select(ClientRequirement)
        .where(
            ClientRequirement.client_id == client.id,
            ClientRequirement.notes == MARKER,
        )
        .order_by(ClientRequirement.created_at.desc())
        .limit(1)
    )

    transaction = criteria.get("transaction")

    # No transaction means the assistant no longer has an active search.
    if transaction is None:
        if requirement is not None:
            requirement.is_active = False
        return

    try:
        listing_type = ListingType(transaction)
    except (ValueError, TypeError):
        return

    if requirement is None:
        requirement = ClientRequirement(
            client_id=client.id,
            notes=MARKER,
            listing_type=listing_type,
        )
        session.add(requirement)

    requirement.listing_type = listing_type
    requirement.is_active = True

    currency = criteria.get("currency", "IRT")
    requirement.currency = currency if isinstance(currency, str) else "IRT"

    requirement.property_types = _string_list(
        criteria.get("property_types", [])
    )

    money_fields = (
        ("min_price", "min_price"),
        ("max_price", "max_price"),
        ("min_deposit", "min_deposit"),
        ("max_deposit", "max_deposit"),
        ("min_monthly_rent", "min_rent"),
        ("max_monthly_rent", "max_rent"),
        ("min_area_sqm", "min_area"),
        ("max_area_sqm", "max_area"),
    )

    for column, key in money_fields:
        setattr(
            requirement,
            column,
            _decimal(criteria.get(key)),
        )

    requirement.min_bedrooms = criteria.get("min_bedrooms")

    city = criteria.get("city")
    requirement.cities = (
        [city.strip()[:64]]
        if isinstance(city, str) and city.strip()
        else []
    )

    requirement.districts = _string_list(
        criteria.get("districts", [])
    )

    amenities = [
        key
        for key in ("parking", "elevator", "storage")
        if criteria.get(key)
    ]

    custom_features = _string_list(
        criteria.get("features", [])
    )

    requirement.must_have_features = list(
        dict.fromkeys(
            [
                *amenities,
                *custom_features,
            ]
        )
    )

    role = (
        "buyer"
        if listing_type == ListingType.SALE
        else "tenant"
    )

    client_types = list(client.client_types or [])

    if role not in client_types:
        client.client_types = [*client_types, role]

    lead = await session.scalar(
        select(Lead)
        .where(
            Lead.client_id == client.id,
            Lead.stage.not_in(
                [LeadStage.WON, LeadStage.LOST]
            ),
        )
        .order_by(Lead.created_at.desc())
        .limit(1)
    )

    if lead is not None:
        lead.interested_listing_type = listing_type

        if listing_type == ListingType.SALE:
            budget = criteria.get("max_price")
        else:
            # Deposit is the primary rental budget; if it is absent,
            # use the monthly rent ceiling.
            budget = criteria.get("max_deposit")
            if budget is None:
                budget = criteria.get("max_rent")

        lead.budget_max = _decimal(budget)
        lead.currency = requirement.currency
