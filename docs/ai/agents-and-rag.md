# AI agents and RAG

## Providers
Set `LLM_PROVIDER` / `EMBEDDING_PROVIDER` to `openai_compatible` and supply base URL, key and model.
The default `none` makes AI endpoints return HTTP 503. To add a provider, implement `LLMProvider` or
`EmbeddingProvider` and extend its factory. The adapters have **not** been tested against a live service.

Before sending client data to an external provider, decide what personal data may leave the agency, and
check that the provider is reachable and usable from Iran.

## Agent workflow (`agents/common/graph.py`)
`gather context -> generate -> guardrail -> respond | ask a human`

A low-confidence, empty or malformed answer becomes a **pending question** for a manager. Model-reported
confidence is a weak signal; add grounding checks before any answer is sent to clients automatically.

The five agents currently differ only in instructions and allowed tools. Only knowledge retrieval is wired
into the run endpoint's context loader. Domain nodes (property search from extracted criteria, lead scoring,
follow-up drafting) are still to be built.

## Tools (`agents/common/tools.py`)
`search_properties` (structured SQL, restricted fields) and `search_knowledge`. New tools need a Pydantic
argument model with `extra="forbid"`. Never add a tool that accepts SQL.

## RAG
Text is normalized (Arabic/Persian letter forms), split at sentence boundaries, embedded and stored with the
model name. Retrieval only compares vectors produced by the current model. Documents saved while no
provider is configured stay `pending`; call `POST /api/v1/knowledge/documents/{id}/reindex` later.

## Access control
Documents are `internal` (default) or `public`. Only `public` documents reach customer-facing agents, and a
property-linked document only while that property is `available`. `manager_assistant` run by a user with
`knowledge:read` sees everything. The `search_knowledge` tool is customer-safe unless server code widens it
with `app.rag.context.knowledge_audience`. `retrieve()` itself defaults to STAFF: pass
`audience=Audience.CUSTOMER` if you call it directly for a customer. CRM tables are never indexed.

## Files and reindexing
Upload `.txt`, `.md`, `.docx` or `.pdf` (5 MB, 200,000 characters). Scanned PDFs need OCR, which is not
included, and Persian PDF text can come out in the wrong order, so check it or prefer `.docx`.
After changing `EMBEDDING_MODEL` run `python -m scripts.reindex_knowledge --all`.

## Reliability
The LLM is retried on timeouts, connection errors, 408, 429 and 5xx (`LLM_MAX_ATTEMPTS`,
`LLM_TIMEOUT_SECONDS`). Run responses list `sources`: the documents given to the model, not proof that the
answer used them.
