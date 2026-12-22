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
