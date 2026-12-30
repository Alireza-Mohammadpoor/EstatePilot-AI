"""Who a retrieval is for, and which documents it used.

Both are set by trusted server code. Neither is ever a tool argument, so a model cannot change them.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from enum import StrEnum


class Audience(StrEnum):
    CUSTOMER = "customer"  # only documents published as public
    STAFF = "staff"  # every document


_audience: ContextVar[Audience | None] = ContextVar("knowledge_audience", default=None)
_sources: ContextVar[list[dict] | None] = ContextVar("knowledge_sources", default=None)


def current_audience(default: Audience) -> Audience:
    return _audience.get() or default


@contextmanager
def knowledge_audience(audience: Audience) -> Iterator[None]:
    token = _audience.set(audience)
    try:
        yield
    finally:
        _audience.reset(token)


@contextmanager
def collect_sources() -> Iterator[list[dict]]:
    """Gather the documents retrieved inside this block, one entry per document."""
    found: list[dict] = []
    token = _sources.set(found)
    try:
        yield found
    finally:
        _sources.reset(token)


def record_sources(chunks: Sequence[object]) -> None:
    found = _sources.get()
    if found is None:
        return
    seen = {source["document_id"] for source in found}
    for chunk in chunks:
        document_id = getattr(chunk, "document_id", None)
        if document_id is None or str(document_id) in seen:
            continue
        seen.add(str(document_id))
        found.append({"document_id": str(document_id), "title": chunk.title})
