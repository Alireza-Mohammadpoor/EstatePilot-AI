import hashlib

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import IndexStatus
from app.integrations.embeddings.base import EmbeddingProvider
from app.modules.knowledge_base.models import KnowledgeChunk, KnowledgeDocument
from app.rag.chunking import chunk_text


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


async def index_document(
    session: AsyncSession, document: KnowledgeDocument, embedder: EmbeddingProvider, batch_size: int = 32
) -> int:
    """(Re)build chunks for one document. Old chunks are replaced only after embedding succeeds."""
    chunks = chunk_text(document.content)
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), batch_size):
        vectors += await embedder.embed(chunks[start:start + batch_size])
    await session.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id))
    session.add_all(
        KnowledgeChunk(
            document_id=document.id, chunk_index=i, content=c, embedding=v, embedding_model=embedder.model
        )
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
    )
    document.status, document.error = IndexStatus.INDEXED, None
    return len(chunks)
