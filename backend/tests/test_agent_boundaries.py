"""The application uses agentcore through re-exports that are the very same objects."""

import importlib

import pytest

REEXPORTS = {
    "app.integrations.llm.base": {
        "ChatMessage": "agentcore.llm",
        "LLMProvider": "agentcore.llm",
        "LLMResponse": "agentcore.llm",
        "UnconfiguredLLM": "agentcore.llm",
        "ProviderError": "agentcore.errors",
        "ProviderNotConfigured": "agentcore.errors",
    },
    "app.integrations.llm.openai_compatible": {"OpenAICompatibleLLM": "agentcore.providers.openai_compatible"},
    "app.agents.common.graph": {
        "AgentOutput": "agentcore.guardrails",
        "AgentState": "agentcore.graph",
        "build_graph": "agentcore.graph",
        "AgentSpec": "agentcore.spec",
    },
}


@pytest.mark.parametrize(
    "old,name,new", [(old, name, new) for old, names in REEXPORTS.items() for name, new in names.items()]
)
def test_old_import_path_gives_the_same_object(old, name, new):
    assert getattr(importlib.import_module(old), name) is getattr(importlib.import_module(new), name)


def test_openai_adapter_and_errors_are_not_duplicated():
    from app.integrations.embeddings import base as embeddings

    assert embeddings.ProviderError is importlib.import_module("agentcore.errors").ProviderError
