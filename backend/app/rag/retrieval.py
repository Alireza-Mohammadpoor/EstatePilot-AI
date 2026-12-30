"""Semantic retrieval over knowledge documents.

Never use this for prices or availability: those come from the `properties` table.
Only knowledge tables are searched; CRM records are never indexed.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import DocumentSourceType, PropertyStatus, Visibility
from app.integrations.embeddings.base import EmbeddingProvider
from app.modules.knowledge_base.models import KnowledgeChunk, KnowledgeDocument
from app.modules.properties.models import Property
from app.rag.context import Audience, current_audience
from app.rag.normalization import normalize_text


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: UUID
    title: str
    content: str
    similarity: float
    chunk_index: int = 0
    source_type: DocumentSourceType | None = None
    visibility: Visibility | None = None
    property_id: UUID | None = None


async def retrieve(
    session: AsyncSession,
    embedder: EmbeddingProvider,
    query: str,
    top_k: int = 5,
    min_similarity: float | None = None,
    *,
    audience: Audience | None = None,
    source_types: Sequence[DocumentSourceType] | None = None,
    property_id: UUID | None = None,
) -> list[RetrievedChunk]:
    """This is a staff-level primitive: the audience defaults to STAFF.

    Anything an agent or a customer reaches must set CUSTOMER, as the search_knowledge tool does.
    """
    audience = audience or current_audience(Audience.STAFF)
    if min_similarity is None:
        min_similarity = get_settings().rag_min_similarity
    [vector] = await embedder.embed([normalize_text(query)])
    distance = KnowledgeChunk.embedding.cosine_distance(vector)
    doc = KnowledgeDocument
    statement = (
        select(
            KnowledgeChunk.document_id, doc.title, KnowledgeChunk.content, KnowledgeChunk.chunk_index,
            doc.source_type, doc.visibility, doc.property_id, distance.label("distance"),
        )
        .join(doc, doc.id == KnowledgeChunk.document_id)
        .where(KnowledgeChunk.embedding_model == embedder.model)
    )
    if audience is not Audience.STAFF:  # fail closed for anything that is not explicitly staff
        available = select(Property.id).where(
            Property.id == doc.property_id, Property.status == PropertyStatus.AVAILABLE
        )
        statement = statement.where(
            doc.visibility == Visibility.PUBLIC, or_(doc.property_id.is_(None), available.exists())
        )
    if source_types:
        statement = statement.where(doc.source_type.in_(source_types))
    if property_id:
        statement = statement.where(doc.property_id == property_id)
    if min_similarity > 0:
        statement = statement.where(distance <= 1 - min_similarity)
    # "+ 0" forces an exact scan. With the HNSW index, filtering happens after the approximate
    # search and can silently return too few rows. One office's knowledge base is small.
    rows = await session.execute(statement.order_by(distance + 0).limit(top_k))
    return [
        RetrievedChunk(document_id, title, content, 1 - dist, index, source_type, visibility, linked)
        for document_id, title, content, index, source_type, visibility, linked, dist in rows
    ]
