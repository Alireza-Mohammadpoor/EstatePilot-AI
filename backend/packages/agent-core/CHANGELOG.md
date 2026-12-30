# Changelog

## Unreleased

- `retry.RetryPolicy` and `retry.RetryingLLM`: bounded retries with exponential backoff and a per-attempt timeout.
- `ProviderError.retryable`, `ProviderTimeoutError`, `RunTimeoutError`.
- `AgentSpec.checks` and `AgentSpec.require_approval`.
- `AgentRunner.run(timeout=..., human_in_control=...)`.
- `AgentEvent.reason`.

All additions have defaults that keep 0.2.0 behaviour.

## 0.2.0

A security and correctness release. Some inputs that 0.1.0 accepted are now rejected.

### Stricter output validation
- `confidence` must be a number. Strings such as `"0.9"` are no longer converted, also when constructing `AgentOutput` directly.
- Replies with duplicate keys, `NaN` or `Infinity` are invalid.
- Answers made only of invisible characters, or containing lone surrogates, are invalid.
- A confidence outside 0..1 (possible with a subclass that loosens the field) escalates as `invalid_output`.
- `escalation_reason` raises `ValueError` for a threshold outside 0..1.

### Stricter configuration
- `AgentSpec` rejects a string as `tools`, a `min_confidence` outside 0..1 and an `output_model` that is not an `AgentOutput`. `tools` is stored as a tuple.
- `ToolRegistry.authorize` and `executor` reject a string allow-list.
- `ToolRegistry.register` rejects a non-callable handler and a timeout that is not a positive finite number (`None` used to disable the timeout).
- `OpenAICompatibleLLM` strips whitespace around the API key and raises `ValueError` for characters that cannot be sent in a header.

### Tool execution
- A handler that finishes after its deadline now raises `ToolTimeoutError`, even if it swallowed the cancellation, blocked the event loop or raised an agentcore error.
- New record status `cancelled`.
- `ToolInputError` names only declared fields; unknown keys appear as `<unknown>`. A validator that raises an unexpected exception also becomes `ToolInputError`.

### Runner and prompt
- A run refused for a disallowed tool now emits `run_started` and `run_failed`.
- A cancelled run now emits `run_failed`.
- Pydantic models in the context are sent as JSON objects, not their `str()` form, which included `exclude=True` fields.

### Provider adapter
- Malformed replies and invalid URLs raise `ProviderError`.
- HTTP error messages include the status code.

### Packaging
- Requires `langgraph>=1.0.10,<2` (was `>=0.2`), because older releases have published security advisories.
- Declares the MIT license and author in package metadata.
- Development dependencies require `pytest>=9.0.3`.
