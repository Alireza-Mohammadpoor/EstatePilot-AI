"""(Re)index knowledge documents: `python -m scripts.reindex_knowledge [--all]`.

By default only documents that are pending or failed. Use --all after changing EMBEDDING_MODEL.
"""

import asyncio
import sys

from agentcore.errors import ProviderError
from sqlalchemy import select

from app.core.enums import IndexStatus
from app.db import registry  # noqa: F401
from app.db.session import dispose_engine, get_session_factory
from app.integrations.embeddings.base import get_embedding_provider
from app.modules.knowledge_base.models import KnowledgeDocument
from app.rag.ingestion import index_document


async def main(everything: bool) -> int:
    embedder = get_embedding_provider()
    failed = 0
    try:
        async with get_session_factory()() as session:
            query = select(KnowledgeDocument.id)
            if not everything:
                query = query.where(KnowledgeDocument.status != IndexStatus.INDEXED)
            for document_id in list(await session.scalars(query)):
                document = await session.get(KnowledgeDocument, document_id)
                try:
                    count = await index_document(session, document, embedder)
                    print(f"{document_id}: {count} chunks")
                except ProviderError as exc:
                    document.status, document.error = IndexStatus.FAILED, str(exc)
                    failed += 1
                    print(f"{document_id}: failed")
                await session.commit()
    finally:
        await dispose_engine()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main("--all" in sys.argv[1:])))
