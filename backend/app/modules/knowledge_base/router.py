import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.crud import audit, paginate
from app.api.deps import SessionDep, require_permission
from app.core.enums import DocumentSourceType, IndexStatus
from app.core.schemas import Page, ReadModel
from app.integrations.embeddings.base import get_embedding_provider
from app.integrations.llm.base import ProviderError, ProviderNotConfigured
from app.modules.knowledge_base.models import KnowledgeDocument
from app.modules.users.models import User
from app.rag.ingestion import content_hash, index_document
from app.rag.retrieval import retrieve

router = APIRouter()


class DocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    source_type: DocumentSourceType
    content: str = Field(min_length=10, max_length=200_000)


class DocumentRead(ReadModel):
    title: str
    source_type: DocumentSourceType
    status: IndexStatus
    error: str | None


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)


async def _try_index(session, document: KnowledgeDocument) -> None:
    try:
        await index_document(session, document, get_embedding_provider())
    except ProviderNotConfigured:
        document.status = IndexStatus.PENDING
    except ProviderError as exc:
        document.status, document.error = IndexStatus.FAILED, str(exc)


@router.get("/documents", response_model=Page[DocumentRead])
async def list_documents(
    session: SessionDep, _: User = Depends(require_permission("knowledge:read")),
    limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
):
    return await paginate(session, select(KnowledgeDocument), KnowledgeDocument.created_at, limit, offset)


@router.post("/documents", response_model=DocumentRead, status_code=201)
async def create_document(
    payload: DocumentCreate, session: SessionDep, user: User = Depends(require_permission("knowledge:write"))
):
    document = KnowledgeDocument(
        **payload.model_dump(), content_hash=content_hash(payload.content), created_by_id=user.id
    )
    session.add(document)
    await session.flush()
    await _try_index(session, document)
    audit(session, user, "create", document, {"title": payload.title})
    await session.flush()
    await session.refresh(document)
    return document


@router.post("/documents/{document_id}/reindex", response_model=DocumentRead)
async def reindex(
    document_id: uuid.UUID, session: SessionDep, _: User = Depends(require_permission("knowledge:write"))
):
    document = await session.get(KnowledgeDocument, document_id)
    if document is None:
        raise HTTPException(404, "Not found")
    await _try_index(session, document)
    await session.flush()
    await session.refresh(document)
    return document


@router.post("/search")
async def search(
    payload: SearchRequest, session: SessionDep, _: User = Depends(require_permission("knowledge:read"))
):
    try:
        return await retrieve(session, get_embedding_provider(), payload.query, payload.top_k)
    except ProviderNotConfigured as exc:
        raise HTTPException(503, str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(502, "Embedding provider request failed") from exc
