"""Controlled tool execution. The application supplies handlers; the core decides whether they run."""

import asyncio
import json
import math
import time
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ValidationError

from agentcore.errors import (
    AgentCoreError,
    ToolExecutionError,
    ToolInputError,
    ToolNotAllowed,
    ToolNotReadOnly,
    ToolResultError,
    ToolTimeoutError,
)
from agentcore.events import AgentEvent, Observer, emit


class Capability(StrEnum):
    READ_ONLY = "read_only"
    SIDE_EFFECT = "side_effect"


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args_model: type[BaseModel]  # must set extra="forbid"
    handler: Callable[[Any, Any], Awaitable[Any]]  # (validated args, deps)
    capability: Capability  # no default: every tool must declare it
    timeout: float = 30  # seconds


def _check_allow_list(allowed: tuple[str, ...]) -> None:
    if isinstance(allowed, str | bytes):  # "in" on a string is a substring match
        raise TypeError("The allow-list must be a sequence of tool names, not a string")


def _describe_invalid_fields(model: type[BaseModel], exc: ValidationError) -> str:
    """Declared field names and error types only. Unknown keys come from the caller and may hold data."""
    declared = set(model.model_fields)
    for field in model.model_fields.values():
        declared.update(alias for alias in (field.alias, field.validation_alias) if isinstance(alias, str))
    problems = []
    for error in exc.errors():
        location = error["loc"]
        if not location:
            name = "<model>"
        else:
            name = location[0] if location[0] in declared else "<unknown>"
        problems.append(f"{name}: {error['type']}")
    return ", ".join(problems)


@dataclass(frozen=True)
class ToolCallRecord:
    name: str
    status: str  # ok | denied | invalid_input | failed | timeout | invalid_result | cancelled
    duration_ms: int


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        if tool.args_model.model_config.get("extra") != "forbid":
            raise ValueError(f"Tool {tool.name}: args_model must set extra='forbid'")
        if not callable(tool.handler):
            raise ValueError(f"Tool {tool.name}: handler must be an async callable")
        valid_type = isinstance(tool.timeout, int | float) and not isinstance(tool.timeout, bool)
        if not (valid_type and math.isfinite(tool.timeout) and tool.timeout > 0):
            raise ValueError(f"Tool {tool.name}: timeout must be a positive, finite number of seconds")
        self._tools[tool.name] = tool

    def __iter__(self) -> Iterator[str]:
        return iter(self._tools)

    def authorize(self, allowed: tuple[str, ...], name: str) -> Tool:
        _check_allow_list(allowed)
        if name not in allowed or name not in self._tools:
            raise ToolNotAllowed(f"Tool not allowed: {name}")
        tool = self._tools[name]
        if tool.capability is not Capability.READ_ONLY:  # v1 runs read-only tools only
            raise ToolNotReadOnly(f"Tool is not read-only: {name}")
        return tool

    def executor(
        self,
        allowed: tuple[str, ...],
        deps: Any = None,
        *,
        observer: Observer | None = None,
        agent: str | None = None,
        run_id: str | None = None,
    ) -> "ToolExecutor":
        return ToolExecutor(self, allowed, deps, observer, agent, run_id)


class ToolExecutor:
    """Runs tools for one agent run."""

    def __init__(
        self,
        registry: ToolRegistry,
        allowed: tuple[str, ...],
        deps: Any,
        observer: Observer | None,
        agent: str | None,
        run_id: str | None,
    ) -> None:
        _check_allow_list(allowed)
        self._registry, self._allowed, self._deps = registry, tuple(allowed), deps
        self._observer, self._agent, self._run_id = observer, agent, run_id
        self.records: list[ToolCallRecord] = []

    async def call(self, name: str, raw_args: dict[str, Any]) -> Any:
        started, status, error = time.monotonic(), "failed", None
        try:
            try:
                tool = self._registry.authorize(self._allowed, name)
            except ToolNotAllowed:
                status = "denied"
                raise
            try:
                args = tool.args_model.model_validate(raw_args)
            except ValidationError as exc:
                status = "invalid_input"
                # Pydantic's own message would echo the values.
                problems = _describe_invalid_fields(tool.args_model, exc)
                raise ToolInputError(f"Invalid arguments for {name} ({problems})") from None
            except Exception as exc:  # a custom validator raised something other than ValueError
                status = "invalid_input"
                raise ToolInputError(f"Invalid arguments for {name} ({type(exc).__name__})") from None

            limit = asyncio.timeout(tool.timeout)

            def overdue() -> bool:
                # expired() alone misses a handler that blocked the event loop past its deadline.
                deadline = limit.when()
                return limit.expired() or (deadline is not None and asyncio.get_running_loop().time() >= deadline)

            try:
                async with limit:
                    result = await tool.handler(args, self._deps)
            except Exception as exc:
                if overdue():
                    status = "timeout"
                    raise ToolTimeoutError(f"Tool timed out: {name}") from exc
                if isinstance(exc, AgentCoreError):
                    raise  # provider errors keep their type so applications can react to them
                raise ToolExecutionError(f"Tool failed: {name} ({type(exc).__name__})") from exc
            if overdue():  # the handler swallowed the cancellation or never yielded: discard the late result
                status = "timeout"
                raise ToolTimeoutError(f"Tool timed out: {name}")
            try:
                json.dumps(result, allow_nan=False)
            except (TypeError, ValueError, RecursionError):
                status = "invalid_result"
                raise ToolResultError(f"Tool returned a non-JSON result: {name}") from None
            status = "ok"
            return result
        except BaseException as exc:
            if isinstance(exc, asyncio.CancelledError):
                status = "cancelled"
            error = type(exc).__name__
            raise
        finally:
            duration = int((time.monotonic() - started) * 1000)
            self.records.append(ToolCallRecord(name, status, duration))
            emit(
                self._observer,
                AgentEvent(
                    "tool_finished",
                    self._agent,
                    self._run_id,
                    tool=name,
                    status=status,
                    duration_ms=duration,
                    error=error,
                ),
            )
