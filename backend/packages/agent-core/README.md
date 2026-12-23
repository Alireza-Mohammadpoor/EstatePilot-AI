# agentcore

A reusable Python runtime for building controlled, testable, and human-in-the-loop AI agents.

`agentcore` provides application-independent building blocks for agent execution. It separates core agent logic from application-specific concerns such as APIs, databases, CRM systems, and business workflows.

## Features

- Agent specifications and execution runtime
- LangGraph-based execution workflow
- LLM and provider abstractions
- Controlled tool registration and execution
- Tool capability and execution boundaries
- Context and event contracts
- Guardrails and structured results
- Human-in-the-loop support contracts

## Requirements

- Python 3.12+
- Pydantic 2
- LangGraph

## Installation

Install from a local checkout:

```bash
pip install -e ".[dev,openai]"
```

## Development

Run tests:

```bash
python -m pytest -q
```

Run lint:

```bash
ruff check .
```

## Design Principles

- Keep the core independent of application infrastructure.
- Make tool execution explicit and controlled.
- Separate orchestration from business logic.
- Prefer testable interfaces and predictable execution.
- Keep human review and escalation explicit.

## Current Status

Version `0.1.0` — early development.

The public API may evolve as the package is tested in additional applications.

## License

MIT License. See [LICENSE](LICENSE).
