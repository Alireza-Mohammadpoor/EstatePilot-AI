import asyncio
import uuid

from agentcore.errors import ProviderError, ProviderNotConfigured
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.crud import audit, paginate
from app.api.deps import SessionDep, require_permission
from app.core.enums import DocumentSourceType, IndexStatus, Visibility
from app.core.schemas import Page, ReadModel
from app.integrations.embeddings.base import get_embedding_provider
from app.modules.knowledge_base.models import KnowledgeDocument
from app.modules.properties.models import Property
from app.modules.users.models import User
from app.rag.context import Audience
from app.rag.extraction import MAX_FILE_BYTES, ExtractionError, extract_text
from app.rag.ingestion import content_hash, index_document
from app.rag.retrieval import retrieve

router = APIRouter()


class DocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    source_type: DocumentSourceType
    content: str = Field(min_length=10, max_length=200_000)
    visibility: Visibility = Visibility.INTERNAL
    property_id: uuid.UUID | None = None


class DocumentUpdate(BaseModel):
    visibility: Visibility


class DocumentRead(ReadModel):
    title: str
    source_type: DocumentSourceType
    status: IndexStatus
    error: str | None
    visibility: Visibility
    property_id: uuid.UUID | None


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=5, ge=1, le=20)
    audience: Audience = Audience.STAFF  # "customer" previews what a customer-facing agent can see
    source_types: list[DocumentSourceType] | None = None
    property_id: uuid.UUID | None = None


async def _try_index(session, document: KnowledgeDocument) -> None:
    try:
        await index_document(session, document, get_embedding_provider())
    except ProviderNotConfigured:
        document.status = IndexStatus.PENDING
    except ProviderError as exc:
        document.status, document.error = IndexStatus.FAILED, str(exc)


async def _create(session, user: User, payload: DocumentCreate) -> KnowledgeDocument:
    if payload.property_id and await session.get(Property, payload.property_id) is None:
        raise HTTPException(422, "Unknown property_id")
    document = KnowledgeDocument(
        **payload.model_dump(), content_hash=content_hash(payload.content), created_by_id=user.id
    )
    session.add(document)
    await session.flush()
    await _try_index(session, document)
    audit(session, user, "create", document, {"title": payload.title, "visibility": payload.visibility.value})
    await session.flush()
    await session.refresh(document)
    return document


async def _get_or_404(session, document_id: uuid.UUID) -> KnowledgeDocument:
    document = await session.get(KnowledgeDocument, document_id)
    if document is None:
        raise HTTPException(404, "Not found")
    return document


@router.get("/documents", response_model=Page[DocumentRead])
async def list_documents(
    session: SessionDep, _: User = Depends(require_permission("knowledge:read")),
    limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
    visibility: Visibility | None = None, source_type: DocumentSourceType | None = None,
):
    query = select(KnowledgeDocument)
    if visibility:
        query = query.where(KnowledgeDocument.visibility == visibility)
    if source_type:
        query = query.where(KnowledgeDocument.source_type == source_type)
    return await paginate(session, query, KnowledgeDocument.created_at, limit, offset)


@router.post("/documents", response_model=DocumentRead, status_code=201)
async def create_document(
    payload: DocumentCreate, session: SessionDep, user: User = Depends(require_permission("knowledge:write"))
):
    return await _create(session, user, payload)


@router.post("/documents/upload", response_model=DocumentRead, status_code=201)
async def upload_document(
    session: SessionDep,
    user: User = Depends(require_permission("knowledge:write")),
    file: UploadFile = File(),
    title: str = Form(min_length=2, max_length=300),
    source_type: DocumentSourceType = Form(),
    visibility: Visibility = Form(Visibility.INTERNAL),
    property_id: uuid.UUID | None = Form(None),
):
    data = await file.read(MAX_FILE_BYTES + 1)
    try:
        content = await asyncio.to_thread(extract_text, file.filename or "", data)
    except ExtractionError as exc:
        raise HTTPException(422, str(exc)) from exc
    payload = DocumentCreate(
        title=title, source_type=source_type, content=content, visibility=visibility, property_id=property_id
    )
    return await _create(session, user, payload)


@router.patch("/documents/{document_id}", response_model=DocumentRead)
async def update_document(
    document_id: uuid.UUID, payload: DocumentUpdate, session: SessionDep,
    user: User = Depends(require_permission("knowledge:write")),
):
    document = await _get_or_404(session, document_id)
    document.visibility = payload.visibility
    audit(session, user, "update", document, {"visibility": payload.visibility.value})
    await session.flush()
    await session.refresh(document)
    return document


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: uuid.UUID, session: SessionDep, user: User = Depends(require_permission("knowledge:delete"))
):
    document = await _get_or_404(session, document_id)
    audit(session, user, "delete", document, {"title": document.title})
    await session.delete(document)  # chunks go with it (ON DELETE CASCADE)


@router.post("/documents/{document_id}/reindex", response_model=DocumentRead)
async def reindex(
    document_id: uuid.UUID, session: SessionDep, _: User = Depends(require_permission("knowledge:write"))
):
    document = await _get_or_404(session, document_id)
    await _try_index(session, document)
    await session.flush()
    await session.refresh(document)
    return document


@router.post("/search")
async def search(
    payload: SearchRequest, session: SessionDep, _: User = Depends(require_permission("knowledge:read"))
):
    try:
        return await retrieve(
            session, get_embedding_provider(), payload.query, payload.top_k,
            audience=payload.audience, source_types=payload.source_types, property_id=payload.property_id,
        )
    except ProviderNotConfigured as exc:
        raise HTTPException(503, str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(502, "Embedding provider request failed") from exc
