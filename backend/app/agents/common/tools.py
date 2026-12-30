"""Restricted tools: the ONLY way agents read data. No arbitrary SQL, ever.

Each tool has a validated argument schema and returns a small JSON-safe result.
"""

from decimal import Decimal
from typing import Any

from agentcore.tools import Capability, Tool, ToolRegistry
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ListingType, PropertyStatus
from app.integrations.embeddings.base import get_embedding_provider
from app.modules.properties.models import Property
from app.rag.context import Audience, current_audience, knowledge_audience, record_sources
from app.rag.retrieval import retrieve


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


MIN_KNOWLEDGE_QUERY_LENGTH = 2


class SearchPropertiesArgs(ToolArgs):
    listing_type: ListingType
    city: str | None = None
    max_price: Decimal | None = Field(default=None, ge=0)
    max_monthly_rent: Decimal | None = Field(default=None, ge=0)
    min_bedrooms: int | None = Field(default=None, ge=0)
    limit: int = Field(default=5, ge=1, le=10)


class SearchKnowledgeArgs(ToolArgs):
    query: str = Field(min_length=MIN_KNOWLEDGE_QUERY_LENGTH, max_length=500)


async def search_properties(session: AsyncSession, args: SearchPropertiesArgs) -> list[dict]:
    q = select(Property).where(
        Property.status == PropertyStatus.AVAILABLE, Property.listing_type == args.listing_type
    )
    if args.city:
        q = q.where(Property.city == args.city)
    if args.max_price is not None:
        q = q.where(Property.sale_price <= args.max_price)
    if args.max_monthly_rent is not None:
        q = q.where(Property.monthly_rent <= args.max_monthly_rent)
    if args.min_bedrooms is not None:
        q = q.where(Property.bedrooms >= args.min_bedrooms)
    # Explicit allow-list of fields: no owner details or exact address.
    return [
        {"code": p.code, "title": p.title, "city": p.city, "district": p.district,
         "sale_price": str(p.sale_price) if p.sale_price is not None else None,
         "deposit": str(p.deposit_amount) if p.deposit_amount is not None else None,
         "monthly_rent": str(p.monthly_rent) if p.monthly_rent is not None else None,
         "currency": p.currency, "bedrooms": p.bedrooms}
        for p in await session.scalars(q.limit(args.limit))
    ]


async def search_knowledge(session: AsyncSession, args: SearchKnowledgeArgs) -> list[dict]:
    # Customer-safe unless trusted server code has widened the audience.
    with knowledge_audience(current_audience(Audience.CUSTOMER)):
        chunks = await retrieve(session, get_embedding_provider(), args.query)
    record_sources(chunks)
    return [{"title": c.title, "content": c.content, "similarity": round(c.similarity, 3)} for c in chunks]


TOOLS = ToolRegistry()
TOOLS.register(Tool(
    "search_properties", "Search available properties.", SearchPropertiesArgs,
    lambda args, session: search_properties(session, args), Capability.READ_ONLY,
))
TOOLS.register(Tool(
    "search_knowledge", "Search the agency knowledge base.", SearchKnowledgeArgs,
    lambda args, session: search_knowledge(session, args), Capability.READ_ONLY,
    timeout=65,  # longer than the embedding request's own 60 s limit
))


async def call_tool(session: AsyncSession, allowed: tuple[str, ...], name: str, raw_args: dict) -> Any:
    return await TOOLS.executor(allowed, session).call(name, raw_args)
