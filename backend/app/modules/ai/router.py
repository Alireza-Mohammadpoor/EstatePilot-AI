"""Run agents and handle the human-in-the-loop queue."""

import uuid
from dataclasses import replace
from datetime import UTC, datetime

from agentcore.context import RunContext
from agentcore.errors import AgentCoreError, ProviderError, ProviderNotConfigured, ToolTimeoutError
from agentcore.events import LoggingObserver
from agentcore.runner import AgentRunner
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_serializer
from sqlalchemy import select

from app.agents.common.tools import MIN_KNOWLEDGE_QUERY_LENGTH, TOOLS
from app.agents.registry import AGENTS
from app.api.crud import audit, paginate
from app.api.deps import SessionDep, require_permission
from app.core.config import get_settings
from app.core.enums import (
    AgentName,
    AgentRunStatus,
    DocumentSourceType,
    PendingQuestionStatus,
)
from app.core.schemas import Page, ReadModel
from app.integrations.llm.factory import get_llm_provider
from app.modules.ai.models import AgentRun, PendingQuestion
from app.modules.knowledge_base.models import KnowledgeDocument
from app.modules.users.models import User
from app.rag.context import Audience, collect_sources, knowledge_audience
from app.rag.ingestion import content_hash

router = APIRouter()

# Agents whose replies are meant for staff. Every other agent is limited to public knowledge.
STAFF_AGENTS = frozenset({AgentName.MANAGER_ASSISTANT})


class RunRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class SourceRef(BaseModel):
    document_id: uuid.UUID
    title: str


class RunResult(BaseModel):
    run_id: uuid.UUID
    status: AgentRunStatus
    answer: str | None = None
    pending_question_id: uuid.UUID | None = None
    sources: list[SourceRef] | None = None  # documents given to the model; omitted when there are none

    @model_serializer(mode="wrap")
    def _omit_empty_sources(self, handler):
        data = handler(self)
        if not data.get("sources"):
            data.pop("sources", None)
        return data


class QuestionRead(ReadModel):
    question: str
    status: PendingQuestionStatus
    answer: str | None


class AnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)
    add_to_knowledge: bool = False


@router.post("/agents/{agent_name}/run", response_model=RunResult)
async def run_agent(
    agent_name: AgentName, payload: RunRequest, session: SessionDep,
    user: User = Depends(require_permission("ai:write")),
):
    spec = AGENTS[agent_name]
    try:
        llm = get_llm_provider()
    except ProviderNotConfigured as exc:
        raise HTTPException(503, str(exc)) from exc

    if get_settings().rag_require_context and "search_knowledge" in spec.tools:
        spec = replace(spec, checks=(*spec.checks, lambda _, context: bool(context)))
    staff = agent_name in STAFF_AGENTS and user.has_permission("knowledge:read")
    audience = Audience.STAFF if staff else Audience.CUSTOMER

    async def load_context(context: RunContext) -> list:
        query = context.input["message"][:500]
        if "search_knowledge" not in spec.tools or len(query) < MIN_KNOWLEDGE_QUERY_LENGTH:
            return []
        try:
            return await context.tools.call("search_knowledge", {"query": query})
        except (ProviderNotConfigured, ProviderError, ToolTimeoutError):
            return []  # without context the guardrail routes to a human

    run = AgentRun(agent_name=agent_name, triggered_by_id=user.id, input=payload.model_dump())
    session.add(run)
    await session.flush()
    runner = AgentRunner(llm, registry=TOOLS, observer=LoggingObserver())
    try:
        with knowledge_audience(audience), collect_sources() as sources:
            result = await runner.run(
                spec, payload.model_dump(), load_context=load_context, deps=session, run_id=str(run.id)
            )
    except ProviderNotConfigured as exc:
        raise HTTPException(503, str(exc)) from exc
    except ProviderError as exc:
        run.status, run.error, run.finished_at = AgentRunStatus.FAILED, str(exc), datetime.now(UTC)
        await session.commit()  # keep the failure record
        raise HTTPException(502, "AI provider request failed") from exc
    except AgentCoreError as exc:
        run.status, run.error, run.finished_at = AgentRunStatus.FAILED, type(exc).__name__, datetime.now(UTC)
        await session.commit()
        raise HTTPException(500, "Agent run failed") from exc

    run.finished_at, run.model = datetime.now(UTC), result.model
    run.output = {"answer": result.draft_answer, "confidence": result.confidence}
    if sources:
        run.output["sources"] = sources
    if result.needs_human:
        run.status = AgentRunStatus.AWAITING_HUMAN
        question = PendingQuestion(
            question=payload.message, agent_run_id=run.id, context={"sources": sources} if sources else None
        )
        session.add(question)
        await session.flush()
        return RunResult(run_id=run.id, status=run.status, pending_question_id=question.id, sources=sources)
    run.status = AgentRunStatus.SUCCEEDED
    return RunResult(run_id=run.id, status=run.status, answer=result.answer, sources=sources)


@router.get("/pending-questions", response_model=Page[QuestionRead])
async def pending_questions(
    session: SessionDep, _: User = Depends(require_permission("pending_questions:answer")),
    status: PendingQuestionStatus = PendingQuestionStatus.OPEN,
    limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
):
    q = select(PendingQuestion).where(PendingQuestion.status == status)
    return await paginate(session, q, PendingQuestion.created_at, limit, offset)


@router.post("/pending-questions/{question_id}/answer", response_model=QuestionRead)
async def answer_question(
    question_id: uuid.UUID, payload: AnswerRequest, session: SessionDep,
    user: User = Depends(require_permission("pending_questions:answer")),
):
    question = await session.get(PendingQuestion, question_id, with_for_update=True)
    if question is None:
        raise HTTPException(404, "Not found")
    if question.status != PendingQuestionStatus.OPEN:
        raise HTTPException(409, "Question is already closed")
    question.status, question.answer = PendingQuestionStatus.ANSWERED, payload.answer
    question.answered_by_id, question.answered_at = user.id, datetime.now(UTC)
    if payload.add_to_knowledge:  # saved as 'pending' until re-indexed
        content = f"{question.question}\n\n{payload.answer}"
        session.add(KnowledgeDocument(
            title=question.question[:300], source_type=DocumentSourceType.FAQ, content=content,
            content_hash=content_hash(content), created_by_id=user.id,
        ))
    # TODO: deliver the answer to the originating conversation and resume the agent run.
    audit(session, user, "update", question, {"answered": True})
    await session.flush()
    await session.refresh(question)
    return question
