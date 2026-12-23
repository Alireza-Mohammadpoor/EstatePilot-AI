from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from agentcore.tools import ToolExecutor


@dataclass(frozen=True)
class RunContext:
    input: dict[str, Any]
    tools: ToolExecutor  # limited to the running agent's allowed tools
    deps: Any = None
    run_id: str | None = None


RunContextLoader = Callable[[RunContext], Awaitable[list[Any]]]
