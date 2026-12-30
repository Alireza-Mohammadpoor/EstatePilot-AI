
"""Create realistic, linked demo data for EstatePilot AI.

Safe properties:
- Does not delete or overwrite existing records.
- Uses deterministic identifiers to avoid duplicate demo records.
- Requires an existing active user.
- Never sends Telegram messages.
"""

import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.enums import (
    AgentName,
    AgentRunStatus,
    ContentType,
    ConversationChannel,
    ConversationStatus,
    DealStage,
    LeadSource,
    LeadStage,
    ListingType,
    MessageDirection,
    OfferStatus,
    PendingQuestionStatus,
    PropertyStatus,
    PropertyType,
    SenderType,
    TaskPriority,
    TaskStatus,
    ViewingStatus,
)
from app.db import registry  # noqa: F401
from app.db.session import dispose_engine, get_session_factory
from app.modules.ai.models import AgentRun, PendingQuestion
from app.modules.clients.models import Client, ClientRequirement
from app.modules.conversations.models import Conversation
from app.modules.deals.models import Deal
from app.modules.leads.models import Lead
from app.modules.messages.models import Message
from app.modules.offers.models import Offer
from app.modules.properties.models import Property, PropertyFeature
from app.modules.tasks.models import Reminder, Task
from app.modules.users.models import User
from app.modules.viewings.models import Viewing


TZ = timezone(timedelta(hours=3, minutes=30))
NOW = datetime.now(TZ)
TODAY = date.today()

DEMO_PREFIX = "DEMO-EP"

CLIENT_DATA = [
    {
        "key": "001",
        "name": "Ù…Ø­Ù…Ø¯ Ø±Ø¶Ø§ÛŒÛŒ",
        "phone": "+989990000001",
        "types": ["buyer"],
        "notes": f"{DEMO_PREFIX}: Ù…Ø´ØªØ±ÛŒ Ù†Ù…ÙˆÙ†Ù‡ Ø®Ø±ÛŒØ¯Ø§Ø±",
    },
    {
        "key": "002",
        "name": "Ø³Ø§Ø±Ø§ Ø§Ø­Ù…Ø¯ÛŒ",
        "phone": "+989990000002",
        "types": ["seller"],
        "notes": f"{DEMO_PREFIX}: Ù…Ø´ØªØ±ÛŒ Ù†Ù…ÙˆÙ†Ù‡ ÙØ±ÙˆØ´Ù†Ø¯Ù‡",
    },
    {
        "key": "003",
        "name": "Ø¹Ù„ÛŒ Ú©Ø±ÛŒÙ…ÛŒ",
        "phone": "+989990000003",
        "types": ["tenant"],
        "notes": f"{DEMO_PREFIX}: Ù…Ø´ØªØ±ÛŒ Ù†Ù…ÙˆÙ†Ù‡ Ù…Ø³ØªØ£Ø¬Ø±",
    },
    {
        "key": "004",
        "name": "Ù…Ø±ÛŒÙ… Ø­Ø³ÛŒÙ†ÛŒ",
        "phone": "+989990000004",
        "types": ["buyer", "tenant"],
        "notes": f"{DEMO_PREFIX}: Ù…Ø´ØªØ±ÛŒ Ù†Ù…ÙˆÙ†Ù‡ Ø®Ø±ÛŒØ¯Ø§Ø± Ùˆ Ù…Ø³ØªØ£Ø¬Ø±",
    },
]

PROPERTY_DATA = [
    {
        "code": "DEMO-EP-001",
        "title": "Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ù…Ø¯Ø±Ù† Ø¯ÙˆØ®ÙˆØ§Ø¨Ù‡ Ø¯Ø± Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯",
        "listing_type": ListingType.SALE,
        "property_type": PropertyType.APARTMENT,
        "sale_price": Decimal("12500000000"),
        "deposit_amount": None,
        "monthly_rent": None,
        "area_sqm": Decimal("115"),
        "bedrooms": 2,
        "bathrooms": 2,
        "parking_spaces": 1,
        "has_storage": True,
        "has_elevator": True,
        "floor": 4,
        "total_floors": 7,
        "district": "Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯",
        "address": "Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯ØŒ Ø®ÛŒØ§Ø¨Ø§Ù† Ø³Ø±Ùˆ",
        "owner_key": "002",
    },
    {
        "code": "DEMO-EP-002",
        "title": "Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ø§Ø¬Ø§Ø±Ù‡â€ŒØ§ÛŒ Ø¯Ø± Ù¾ÙˆÙ†Ú©",
        "listing_type": ListingType.RENT,
        "property_type": PropertyType.APARTMENT,
        "sale_price": None,
        "deposit_amount": Decimal("1000000000"),
        "monthly_rent": Decimal("25000000"),
        "area_sqm": Decimal("90"),
        "bedrooms": 2,
        "bathrooms": 1,
        "parking_spaces": 1,
        "has_storage": True,
        "has_elevator": True,
        "floor": 3,
        "total_floors": 5,
        "district": "Ù¾ÙˆÙ†Ú©",
        "address": "Ù¾ÙˆÙ†Ú©ØŒ Ø¨Ù„ÙˆØ§Ø± Ù‡Ù…ÛŒÙ„Ø§",
        "owner_key": "002",
    },
    {
        "code": "DEMO-EP-003",
        "title": "ÙˆØ§Ø­Ø¯ Ù†ÙˆØ³Ø§Ø² ÛŒÚ©â€ŒØ®ÙˆØ§Ø¨Ù‡ Ø¯Ø± Ø¬Ù†Øªâ€ŒØ¢Ø¨Ø§Ø¯",
        "listing_type": ListingType.SALE,
        "property_type": PropertyType.APARTMENT,
        "sale_price": Decimal("7800000000"),
        "deposit_amount": None,
        "monthly_rent": None,
        "area_sqm": Decimal("78"),
        "bedrooms": 1,
        "bathrooms": 1,
        "parking_spaces": 1,
        "has_storage": True,
        "has_elevator": True,
        "floor": 2,
        "total_floors": 6,
        "district": "Ø¬Ù†Øªâ€ŒØ¢Ø¨Ø§Ø¯",
        "address": "Ø¬Ù†Øªâ€ŒØ¢Ø¨Ø§Ø¯ Ù…Ø±Ú©Ø²ÛŒ",
        "owner_key": "002",
    },
    {
        "code": "DEMO-EP-004",
        "title": "ÙˆÛŒÙ„Ø§ÛŒ Ù…Ø³ØªÙ‚Ù„ Ø¯Ø± Ù„ÙˆØ§Ø³Ø§Ù†",
        "listing_type": ListingType.SALE,
        "property_type": PropertyType.VILLA,
        "sale_price": Decimal("45000000000"),
        "deposit_amount": None,
        "monthly_rent": None,
        "area_sqm": Decimal("280"),
        "bedrooms": 3,
        "bathrooms": 3,
        "parking_spaces": 2,
        "has_storage": True,
        "has_elevator": False,
        "floor": None,
        "total_floors": None,
        "district": "Ù„ÙˆØ§Ø³Ø§Ù†",
        "address": "Ù„ÙˆØ§Ø³Ø§Ù†ØŒ Ù…Ø­Ø¯ÙˆØ¯Ù‡ Ø¨Ù„ÙˆØ§Ø± Ø§Ù…Ø§Ù… Ø®Ù…ÛŒÙ†ÛŒ",
        "owner_key": "002",
    },
]

FEATURES = {
    "DEMO-EP-001": [
        ("balcony", "ØªØ±Ø§Ø³"),
        ("central_heating", "Ø³ÛŒØ³ØªÙ… Ú¯Ø±Ù…Ø§ÛŒØ´ Ù…Ø±Ú©Ø²ÛŒ"),
    ],
    "DEMO-EP-002": [
        ("balcony", "Ø¨Ø§Ù„Ú©Ù†"),
        ("security", "Ù†Ú¯Ù‡Ø¨Ø§Ù†ÛŒ"),
    ],
    "DEMO-EP-003": [
        ("renovated", "Ø¨Ø§Ø²Ø³Ø§Ø²ÛŒâ€ŒØ´Ø¯Ù‡"),
    ],
    "DEMO-EP-004": [
        ("garden", "Ø¨Ø§Øº Ø§Ø®ØªØµØ§ØµÛŒ"),
        ("pool", "Ø§Ø³ØªØ®Ø±"),
    ],
}


async def get_or_create_client(session, data, agent_id):
    existing = await session.scalar(
        select(Client).where(Client.phone == data["phone"])
    )

    if existing:
        if not (existing.notes or "").startswith(DEMO_PREFIX):
            raise RuntimeError(
                f"Phone {data['phone']} already belongs to a non-demo client. "
                "No existing record was modified."
            )
        return existing, False

    client = Client(
        full_name=data["name"],
        phone=data["phone"],
        client_types=data["types"],
        preferred_language="fa",
        source=LeadSource.OTHER,
        notes=data["notes"],
        assigned_agent_id=agent_id,
        is_active=True,
    )
    session.add(client)
    await session.flush()
    return client, True


async def get_or_create_property(session, data, clients, agent_id):
    existing = await session.scalar(
        select(Property).where(Property.code == data["code"])
    )

    if existing:
        if not (existing.description or "").startswith(DEMO_PREFIX):
            raise RuntimeError(
                f"Property code {data['code']} already belongs to a non-demo property."
            )
        return existing, False

    property_data = dict(data)
    property_data.pop("code")
    owner_key = property_data.pop("owner_key")

    prop = Property(
        code=data["code"],
        title=data["title"],
        description=f"{DEMO_PREFIX}: Ù…Ù„Ú© Ø¢Ø²Ù…Ø§ÛŒØ´ÛŒ Ø¨Ø±Ø§ÛŒ Ù†Ù…Ø§ÛŒØ´ Ø§Ù…Ú©Ø§Ù†Ø§Øª Ø³Ø§Ù…Ø§Ù†Ù‡.",
        listing_type=data["listing_type"],
        property_type=data["property_type"],
        status=PropertyStatus.AVAILABLE,
        currency="IRT",
        is_price_negotiable=True,
        city="ØªÙ‡Ø±Ø§Ù†",
        build_year_jalali=1402,
        available_from=TODAY,
        published_at=NOW,
        assigned_agent_id=agent_id,
        owner_client_id=clients[owner_key].id,
        **{
            key: value
            for key, value in property_data.items()
            if key not in {"title", "listing_type", "property_type"}
        },
    )
    session.add(prop)
    await session.flush()

    for key, value in FEATURES[data["code"]]:
        session.add(PropertyFeature(property_id=prop.id, key=key, value=value))

    await session.flush()
    return prop, True


async def main():
    created = {}
    skipped = {}

    async with get_session_factory()() as session:
        try:
            user = await session.scalar(
                select(User)
                .where(User.is_active.is_(True))
                .order_by(User.is_superuser.desc(), User.created_at.asc())
                .limit(1)
            )

            if user is None:
                raise RuntimeError(
                    "No active user found. Run the existing seed.py first "
                    "and make sure an administrator exists."
                )

            print(f"Using existing user: {user.email}")

            # -------------------------------------------------
            # 1. Clients
            # -------------------------------------------------
            clients = {}

            for data in CLIENT_DATA:
                client, was_created = await get_or_create_client(
                    session, data, user.id
                )
                clients[data["key"]] = client
                created["clients"] = created.get("clients", 0) + int(was_created)
                skipped["clients"] = skipped.get("clients", 0) + int(not was_created)

            # -------------------------------------------------
            # 2. Client requirements
            # -------------------------------------------------
            requirements = [
                {
                    "key": "001",
                    "listing_type": ListingType.SALE,
                    "property_types": ["apartment"],
                    "max_price": Decimal("14000000000"),
                    "min_area_sqm": Decimal("90"),
                    "max_area_sqm": Decimal("140"),
                    "min_bedrooms": 2,
                    "cities": ["ØªÙ‡Ø±Ø§Ù†"],
                    "districts": ["Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯", "Ù¾ÙˆÙ†Ú©"],
                    "features": ["parking", "elevator"],
                },
                {
                    "key": "003",
                    "listing_type": ListingType.RENT,
                    "property_types": ["apartment"],
                    "max_deposit": Decimal("1200000000"),
                    "max_monthly_rent": Decimal("30000000"),
                    "min_area_sqm": Decimal("70"),
                    "max_area_sqm": Decimal("110"),
                    "min_bedrooms": 2,
                    "cities": ["ØªÙ‡Ø±Ø§Ù†"],
                    "districts": ["Ù¾ÙˆÙ†Ú©", "Ø¬Ù†Øªâ€ŒØ¢Ø¨Ø§Ø¯"],
                    "features": ["parking"],
                },
            ]

            for item in requirements:
                marker = f"{DEMO_PREFIX}: requirement {item['key']}"
                existing = await session.scalar(
                    select(ClientRequirement).where(
                        ClientRequirement.notes == marker
                    )
                )
                if existing:
                    skipped["requirements"] = skipped.get("requirements", 0) + 1
                    continue

                session.add(
                    ClientRequirement(
                        client_id=clients[item["key"]].id,
                        listing_type=item["listing_type"],
                        property_types=item["property_types"],
                        currency="IRT",
                        max_price=item.get("max_price"),
                        max_deposit=item.get("max_deposit"),
                        max_monthly_rent=item.get("max_monthly_rent"),
                        min_area_sqm=item.get("min_area_sqm"),
                        max_area_sqm=item.get("max_area_sqm"),
                        min_bedrooms=item.get("min_bedrooms"),
                        cities=item["cities"],
                        districts=item["districts"],
                        must_have_features=item["features"],
                        notes=marker,
                        is_active=True,
                    )
                )
                created["requirements"] = created.get("requirements", 0) + 1

            await session.flush()

            # -------------------------------------------------
            # 3. Properties
            # -------------------------------------------------
            properties = {}

            for data in PROPERTY_DATA:
                prop, was_created = await get_or_create_property(
                    session, data, clients, user.id
                )
                properties[data["code"]] = prop
                created["properties"] = created.get("properties", 0) + int(was_created)
                skipped["properties"] = skipped.get("properties", 0) + int(not was_created)

            # -------------------------------------------------
            # 4. Leads
            # -------------------------------------------------
            lead_specs = [
                {
                    "key": "001",
                    "property": "DEMO-EP-001",
                    "stage": LeadStage.QUALIFIED,
                    "listing": ListingType.SALE,
                    "budget": Decimal("14000000000"),
                    "score": 92,
                },
                {
                    "key": "003",
                    "property": "DEMO-EP-002",
                    "stage": LeadStage.VIEWING_SCHEDULED,
                    "listing": ListingType.RENT,
                    "budget": Decimal("1200000000"),
                    "score": 85,
                },
                {
                    "key": "004",
                    "property": "DEMO-EP-003",
                    "stage": LeadStage.NEW,
                    "listing": ListingType.SALE,
                    "budget": Decimal("9000000000"),
                    "score": 68,
                },
            ]

            leads = {}

            for spec in lead_specs:
                marker = f"{DEMO_PREFIX}: lead {spec['key']}"
                lead = await session.scalar(
                    select(Lead).where(Lead.qualification_summary == marker)
                )
                was_created = lead is None

                if lead is None:
                    lead = Lead(
                        client_id=clients[spec["key"]].id,
                        source=LeadSource.TELEGRAM,
                        stage=spec["stage"],
                        interested_listing_type=spec["listing"],
                        property_id=properties[spec["property"]].id,
                        budget_max=spec["budget"],
                        currency="IRT",
                        qualification_score=spec["score"],
                        qualification_summary=marker,
                        assigned_agent_id=user.id,
                        next_follow_up_at=NOW + timedelta(days=1),
                    )
                    session.add(lead)
                    await session.flush()

                leads[spec["key"]] = lead
                created["leads"] = created.get("leads", 0) + int(was_created)
                skipped["leads"] = skipped.get("leads", 0) + int(not was_created)

            # -------------------------------------------------
            # 5. Deal
            # -------------------------------------------------
            deal = await session.scalar(
                select(Deal).where(
                    Deal.property_id == properties["DEMO-EP-001"].id,
                    Deal.client_id == clients["001"].id,
                    Deal.lead_id == leads["001"].id,
                )
            )

            if deal is None:
                deal = Deal(
                    property_id=properties["DEMO-EP-001"].id,
                    client_id=clients["001"].id,
                    lead_id=leads["001"].id,
                    agent_id=user.id,
                    deal_type=ListingType.SALE,
                    stage=DealStage.NEGOTIATION,
                    currency="IRT",
                    agreed_price=Decimal("12200000000"),
                    commission_amount=Decimal("244000000"),
                    expected_close_date=TODAY + timedelta(days=14),
                )
                session.add(deal)
                await session.flush()
                created["deals"] = 1
            else:
                created["deals"] = 0
                skipped["deals"] = 1

            # -------------------------------------------------
            # 6. Tasks
            # -------------------------------------------------
            task_specs = [
                (
                    "Ù¾ÛŒÚ¯ÛŒØ±ÛŒ Ù…Ø´ØªØ±ÛŒ Ù…Ø­Ù…Ø¯ Ø±Ø¶Ø§ÛŒÛŒ",
                    "ØªÙ…Ø§Ø³ Ø¨Ø±Ø§ÛŒ Ø¨Ø±Ø±Ø³ÛŒ Ù¾ÛŒØ´Ù†Ù‡Ø§Ø¯ Ø®Ø±ÛŒØ¯ Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯",
                    TaskPriority.HIGH,
                    NOW + timedelta(hours=5),
                    clients["001"],
                    leads["001"],
                    properties["DEMO-EP-001"],
                ),
                (
                    "Ù‡Ù…Ø§Ù‡Ù†Ú¯ÛŒ Ø¨Ø§Ø²Ø¯ÛŒØ¯ Ù…Ù„Ú© Ù¾ÙˆÙ†Ú©",
                    "ØªØ£ÛŒÛŒØ¯ Ø³Ø§Ø¹Øª Ø¨Ø§Ø²Ø¯ÛŒØ¯ Ùˆ Ù‡Ù…Ø§Ù‡Ù†Ú¯ÛŒ Ø¨Ø§ Ù…Ø§Ù„Ú©",
                    TaskPriority.URGENT,
                    NOW + timedelta(hours=2),
                    clients["003"],
                    leads["003"],
                    properties["DEMO-EP-002"],
                ),
                (
                    "Ø¨Ø±Ø±Ø³ÛŒ Ù…Ø¯Ø§Ø±Ú© Ù‚Ø±Ø§Ø±Ø¯Ø§Ø¯",
                    "Ø¨Ø±Ø±Ø³ÛŒ Ù…Ø¯Ø§Ø±Ú© Ø§ÙˆÙ„ÛŒÙ‡ Ù…Ø¹Ø§Ù…Ù„Ù‡ Ùˆ Ø¢Ù…Ø§Ø¯Ù‡â€ŒØ³Ø§Ø²ÛŒ Ù¾Ø±ÙˆÙ†Ø¯Ù‡",
                    TaskPriority.MEDIUM,
                    NOW + timedelta(days=2),
                    clients["001"],
                    leads["001"],
                    properties["DEMO-EP-001"],
                ),
                (
                    "Ù¾ÛŒÚ¯ÛŒØ±ÛŒ Ù…Ø´ØªØ±ÛŒ Ø¬Ø¯ÛŒØ¯",
                    "ØªÙ…Ø§Ø³ Ø§ÙˆÙ„ÛŒÙ‡ Ø¨Ø±Ø§ÛŒ ØªÚ©Ù…ÛŒÙ„ Ø§Ø·Ù„Ø§Ø¹Ø§Øª Ù†ÛŒØ§Ø² Ù…Ø´ØªØ±ÛŒ",
                    TaskPriority.LOW,
                    NOW - timedelta(days=1),
                    clients["004"],
                    leads["004"],
                    properties["DEMO-EP-003"],
                ),
            ]

            tasks = {}

            for index, (title, description, priority, due, client, lead, prop) in enumerate(task_specs, 1):
                marker = f"{DEMO_PREFIX}: {title}"
                task = await session.scalar(
                    select(Task).where(Task.description.startswith(marker)).limit(1)
                )
                was_created = task is None

                if task is None:
                    task = Task(
                        title=title,
                        description=marker + "\n" + description,
                        status=TaskStatus.TODO,
                        priority=priority,
                        assignee_id=user.id,
                        created_by_id=user.id,
                        due_at=due,
                        client_id=client.id,
                        lead_id=lead.id,
                        property_id=prop.id,
                    )
                    session.add(task)
                    await session.flush()

                tasks[str(index)] = task
                created["tasks"] = created.get("tasks", 0) + int(was_created)
                skipped["tasks"] = skipped.get("tasks", 0) + int(not was_created)

            # -------------------------------------------------
            # 7. Reminders
            # -------------------------------------------------
            reminder_marker = f"{DEMO_PREFIX}: reminder for task 1"
            reminder = await session.scalar(
                select(Reminder).where(Reminder.message == reminder_marker)
            )

            if reminder is None:
                session.add(
                    Reminder(
                        user_id=user.id,
                        task_id=tasks["1"].id,
                        message=reminder_marker,
                        remind_at=NOW + timedelta(hours=4),
                    )
                )
                created["reminders"] = 1
            else:
                skipped["reminders"] = 1

            # -------------------------------------------------
            # 8. Viewings
            # -------------------------------------------------
            viewing_marker = f"{DEMO_PREFIX}: viewing 001"
            viewing = await session.scalar(
                select(Viewing).where(Viewing.notes.startswith(viewing_marker)).limit(1)
            )

            if viewing is None:
                session.add(
                    Viewing(
                        property_id=properties["DEMO-EP-002"].id,
                        client_id=clients["003"].id,
                        lead_id=leads["003"].id,
                        agent_id=user.id,
                        scheduled_at=NOW + timedelta(days=1),
                        duration_minutes=45,
                        status=ViewingStatus.CONFIRMED,
                        notes=viewing_marker + "\nØ¨Ø§Ø²Ø¯ÛŒØ¯ Ø¢Ø²Ù…Ø§ÛŒØ´ÛŒ Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ù¾ÙˆÙ†Ú©",
                    )
                )
                created["viewings"] = 1
            else:
                skipped["viewings"] = 1

            # -------------------------------------------------
            # 9. Offers
            # -------------------------------------------------
            offer_marker = f"{DEMO_PREFIX}: offer 001"
            offer = await session.scalar(
                select(Offer).where(Offer.notes == offer_marker)
            )

            if offer is None:
                session.add(
                    Offer(
                        property_id=properties["DEMO-EP-001"].id,
                        client_id=clients["001"].id,
                        deal_id=deal.id,
                        created_by_id=user.id,
                        status=OfferStatus.SUBMITTED,
                        currency="IRT",
                        offered_price=Decimal("12000000000"),
                        expires_at=NOW + timedelta(days=3),
                        notes=offer_marker,
                    )
                )
                created["offers"] = 1
            else:
                skipped["offers"] = 1

            # -------------------------------------------------
            # 10. Demo Telegram conversation
            # -------------------------------------------------
            chat_id = -900000000000001
            conversation = await session.scalar(
                select(Conversation).where(
                    Conversation.channel == ConversationChannel.TELEGRAM,
                    Conversation.external_chat_id == chat_id,
                )
            )

            if conversation is not None and conversation.client_id != clients["001"].id:
                raise RuntimeError(
                    "Demo Telegram chat ID is already assigned to another client."
                )

            if conversation is None:
                conversation = Conversation(
                    channel=ConversationChannel.TELEGRAM,
                    external_chat_id=chat_id,
                    client_id=clients["001"].id,
                    assigned_user_id=user.id,
                    status=ConversationStatus.AI_HANDLING,
                    ai_enabled=True,
                    last_message_at=NOW,
                )
                session.add(conversation)
                await session.flush()
                created["conversations"] = 1
            else:
                skipped["conversations"] = 1

            # Message IDs are negative synthetic values. No Telegram API is called.
            message_specs = [
                (
                    -900000000000011,
                    MessageDirection.INBOUND,
                    SenderType.CLIENT,
                    "Ø³Ù„Ø§Ù…ØŒ Ø¯Ù†Ø¨Ø§Ù„ ÛŒÚ© Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ø¯ÙˆØ®ÙˆØ§Ø¨Ù‡ Ø¯Ø± Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯ Ù‡Ø³ØªÙ….",
                ),
                (
                    -900000000000012,
                    MessageDirection.OUTBOUND,
                    SenderType.AI,
                    "Ø³Ù„Ø§Ù…ØŒ Ø®ÙˆØ´ Ø¢Ù…Ø¯ÛŒØ¯. Ø¨ÙˆØ¯Ø¬Ù‡ Ù…ÙˆØ±Ø¯Ù†Ø¸Ø±ØªØ§Ù† Ø¨Ø±Ø§ÛŒ Ø®Ø±ÛŒØ¯ Ú†Ù‚Ø¯Ø± Ø§Ø³ØªØŸ",
                ),
                (
                    -900000000000013,
                    MessageDirection.INBOUND,
                    SenderType.CLIENT,
                    "Ø­Ø¯ÙˆØ¯ Û±Û´ Ù…ÛŒÙ„ÛŒØ§Ø±Ø¯ ØªÙˆÙ…Ø§Ù†. Ù¾Ø§Ø±Ú©ÛŒÙ†Ú¯ Ù‡Ù… Ø­ØªÙ…Ø§Ù‹ Ø¯Ø§Ø´ØªÙ‡ Ø¨Ø§Ø´Ø¯.",
                ),
                (
                    -900000000000014,
                    MessageDirection.OUTBOUND,
                    SenderType.AI,
                    "Ù…ØªÙˆØ¬Ù‡ Ø´Ø¯Ù…. Ú†Ù†Ø¯ Ú¯Ø²ÛŒÙ†Ù‡ Ù…Ø·Ø§Ø¨Ù‚ Ø´Ø±Ø§ÛŒØ· Ø´Ù…Ø§ Ù¾ÛŒØ¯Ø§ Ú©Ø±Ø¯Ù…. Ù‡Ù…Ú©Ø§Ø±Ø§Ù† Ù…Ø§ Ù‡Ù… Ù…ÛŒâ€ŒØªÙˆØ§Ù†Ù†Ø¯ Ø¨Ø±Ø§ÛŒ Ø¨Ø§Ø²Ø¯ÛŒØ¯ Ù‡Ù…Ø§Ù‡Ù†Ú¯ Ú©Ù†Ù†Ø¯.",
                ),
            ]

            for message_id, direction, sender, content in message_specs:
                existing = await session.scalar(
                    select(Message).where(
                        Message.conversation_id == conversation.id,
                        Message.external_message_id == message_id,
                    )
                )

                if existing is None:
                    session.add(
                        Message(
                            conversation_id=conversation.id,
                            direction=direction,
                            sender_type=sender,
                            sender_user_id=user.id if sender == SenderType.EMPLOYEE else None,
                            content_type=ContentType.TEXT,
                            content=content,
                            external_message_id=message_id,
                            payload={"demo": True, "source": "seed_demo"},
                        )
                    )
                    created["messages"] = created.get("messages", 0) + 1
                else:
                    skipped["messages"] = skipped.get("messages", 0) + 1

            # -------------------------------------------------
            # 11. Agent run
            # -------------------------------------------------
            run_marker = f"{DEMO_PREFIX}-AGENT-RUN-001"
            agent_run = await session.scalar(
                select(AgentRun).where(
                    AgentRun.input["demo_key"].as_string() == run_marker
                )
            )

            if agent_run is None:
                agent_run = AgentRun(
                    agent_name=AgentName.PROPERTY_MATCHING,
                    status=AgentRunStatus.AWAITING_HUMAN,
                    triggered_by_id=user.id,
                    conversation_id=conversation.id,
                    client_id=clients["001"].id,
                    input={
                        "demo_key": run_marker,
                        "customer_request": "Ø¢Ù¾Ø§Ø±ØªÙ…Ø§Ù† Ø¯ÙˆØ®ÙˆØ§Ø¨Ù‡ Ø¯Ø± Ø³Ø¹Ø§Ø¯Øªâ€ŒØ¢Ø¨Ø§Ø¯ ØªØ§ Û±Û´ Ù…ÛŒÙ„ÛŒØ§Ø±Ø¯ ØªÙˆÙ…Ø§Ù†",
                    },
                    output={
                        "matched_property_codes": [
                            "DEMO-EP-001",
                            "DEMO-EP-003",
                        ],
                        "confidence": 0.92,
                    },
                    model="demo-model",
                    tokens_in=120,
                    tokens_out=85,
                )
                session.add(agent_run)
                await session.flush()
                created["agent_runs"] = 1
            else:
                skipped["agent_runs"] = 1

            # -------------------------------------------------
            # 12. Pending question
            # -------------------------------------------------
            question_marker = (
                f"{DEMO_PREFIX}: Ø¢ÛŒØ§ Ø§Ù…Ú©Ø§Ù† Ø¨Ø§Ø²Ø¯ÛŒØ¯ Ù…Ù„Ú© Ø¯Ø± Ø±ÙˆØ² Ù¾Ù†Ø¬Ø´Ù†Ø¨Ù‡ ÙˆØ¬ÙˆØ¯ Ø¯Ø§Ø±Ø¯ØŸ"
            )
            question = await session.scalar(
                select(PendingQuestion).where(
                    PendingQuestion.question == question_marker
                )
            )

            if question is None:
                session.add(
                    PendingQuestion(
                        question=question_marker,
                        context={
                            "demo": True,
                            "client_name": clients["001"].full_name,
                            "property_code": "DEMO-EP-001",
                            "reason": "Ù†ÛŒØ§Ø²Ù…Ù†Ø¯ ØªØ£ÛŒÛŒØ¯ Ø³Ø§Ø¹Øª Ø¨Ø§Ø²Ø¯ÛŒØ¯ ØªÙˆØ³Ø· Ù…Ø¯ÛŒØ± Ø¯ÙØªØ±",
                        },
                        status=PendingQuestionStatus.OPEN,
                        agent_run_id=agent_run.id,
                        conversation_id=conversation.id,
                    )
                )
                created["pending_questions"] = 1
            else:
                skipped["pending_questions"] = 1

            await session.commit()

            print("\n========== DEMO SEED COMPLETED ==========")
            print(f"Administrator: {user.email}")

            for name in sorted(set(created) | set(skipped)):
                print(
                    f"{name}: created={created.get(name, 0)}, "
                    f"already_exists={skipped.get(name, 0)}"
                )

            print("\nNo existing records were deleted or overwritten.")
            print("No Telegram messages were sent.")

        except Exception:
            await session.rollback()
            raise

    await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
