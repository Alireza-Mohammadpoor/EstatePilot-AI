"""Semantic retrieval over knowledge documents.

Never use this for prices or availability: those come from the `properties` table.
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.embeddings.base import EmbeddingProvider
from app.modules.knowledge_base.models import KnowledgeChunk, KnowledgeDocument
from app.utils.text import normalize_persian


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: UUID
    title: str
    content: str
    similarity: float


async def retrieve(
    session: AsyncSession, embedder: EmbeddingProvider, query: str, top_k: int = 5, min_similarity: float = 0.0
) -> list[RetrievedChunk]:
    [vector] = await embedder.embed([normalize_persian(query)])
    distance = KnowledgeChunk.embedding.cosine_distance(vector)
    rows = await session.execute(
        select(KnowledgeChunk, KnowledgeDocument.title, distance.label("distance"))
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(KnowledgeChunk.embedding_model == embedder.model)
        .order_by(distance).limit(top_k)
    )
    return [
        RetrievedChunk(chunk.document_id, title, chunk.content, 1 - dist)
        for chunk, title, dist in rows if 1 - dist >= min_similarity
    ]
