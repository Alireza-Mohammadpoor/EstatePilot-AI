# import asyncio
# from dataclasses import replace

# import pytest
# from pydantic import BaseModel, ConfigDict

# from agentcore.errors import (
#     ProviderError,
#     ToolExecutionError,
#     ToolInputError,
#     ToolNotAllowed,
#     ToolNotReadOnly,
#     ToolResultError,
#     ToolTimeoutError,
# )
# from agentcore.runner import AgentRunner
# from agentcore.spec import AgentSpec
# from agentcore.testing import FakeLLM
# from agentcore.tools import Capability, Tool, ToolRegistry


# class Args(BaseModel):
#     model_config = ConfigDict(extra="forbid")
#     query: str


# def setup(handler=None, **changes):
#     calls, events = [], []

#     async def default(args, deps):
#         calls.append((args.query, deps))
#         return {"found": args.query}

#     class Observer:
#         def on_event(self, event):
#             events.append(event)

#     registry = ToolRegistry()
#     tool = Tool("search", "Search.", Args, handler or default, Capability.READ_ONLY)
#     registry.register(replace(tool, **changes))
#     return registry, registry.executor(("search",), "deps", observer=Observer()), calls, events


# def call(executor, name="search", args=None):
#     return asyncio.run(executor.call(name, {"query": "secret-value"} if args is None else args))


# def test_success_passes_validated_args_and_deps():
#     _, executor, calls, events = setup()
#     assert call(executor) == {"found": "secret-value"}
#     assert calls == [("secret-value", "deps")]
#     assert [(r.name, r.status) for r in executor.records] == [("search", "ok")]
#     assert (events[0].type, events[0].status) == ("tool_finished", "ok")


# @pytest.mark.parametrize("allowed", [(), ("other",)])
# def test_tool_outside_the_allow_list_is_denied(allowed):
#     registry, _, calls, _ = setup()
#     executor = registry.executor(allowed)
#     with pytest.raises(ToolNotAllowed):
#         call(executor)
#     assert calls == [] and executor.records[0].status == "denied"


# @pytest.mark.parametrize("capability", [Capability.SIDE_EFFECT, "read_only", None])
# def test_only_the_read_only_capability_runs(capability):
#     _, executor, calls, _ = setup(capability=capability)
#     with pytest.raises(ToolNotReadOnly):
#         call(executor)
#     assert calls == []


# def test_side_effect_tool_fails_the_run_before_the_llm_is_called():
#     registry, *_ = setup(capability=Capability.SIDE_EFFECT)
#     llm = FakeLLM()
#     with pytest.raises(ToolNotReadOnly):
#         asyncio.run(AgentRunner(llm, registry=registry).run(AgentSpec("a", "i", tools=("search",)), {}))
#     assert llm.calls == []


# @pytest.mark.parametrize("args", [{}, {"query": 1}, {"query": "secret-value", "sql": "x"}])
# def test_invalid_arguments_are_rejected_without_echoing_values(args):
#     _, executor, calls, _ = setup()
#     with pytest.raises(ToolInputError) as error:
#         call(executor, args=args)
#     assert calls == [] and "secret-value" not in str(error.value)
#     assert error.value.__suppress_context__


# def test_handler_errors_are_wrapped_and_events_carry_no_data():
#     async def broken(args, deps):
#         raise KeyError(args.query)

#     _, executor, _, events = setup(broken)
#     with pytest.raises(ToolExecutionError) as error:
#         call(executor)
#     assert "secret-value" not in str(error.value)
#     assert "secret-value" not in repr(events) + repr(executor.records)
#     assert (events[0].status, events[0].error) == ("failed", "ToolExecutionError")


# def test_provider_errors_keep_their_type():
#     async def unavailable(args, deps):
#         raise ProviderError("down")

#     _, executor, *_ = setup(unavailable)
#     with pytest.raises(ProviderError):
#         call(executor)


# def test_timeout():
#     async def slow(args, deps):
#         await asyncio.sleep(5)

#     _, executor, *_ = setup(slow, timeout=0.01)
#     with pytest.raises(ToolTimeoutError):
#         call(executor)
#     assert executor.records[0].status == "timeout"


# def test_a_handlers_own_timeout_is_an_ordinary_failure():
#     async def inner(args, deps):
#         raise TimeoutError

#     _, executor, *_ = setup(inner)
#     with pytest.raises(ToolExecutionError):
#         call(executor)
#     assert executor.records[0].status == "failed"


# @pytest.mark.parametrize("result", [object(), float("nan"), {1, 2}])
# def test_result_must_be_json(result):
#     async def handler(args, deps):
#         return result

#     _, executor, *_ = setup(handler)
#     with pytest.raises(ToolResultError):
#         call(executor)


# def test_registration_rules():
#     class Loose(BaseModel):
#         query: str

#     registry, *_ = setup()
#     with pytest.raises(ValueError, match="already"):
#         registry.register(Tool("search", "", Args, None, Capability.READ_ONLY))
#     with pytest.raises(ValueError, match="forbid"):
#         registry.register(Tool("loose", "", Loose, None, Capability.READ_ONLY))
#     with pytest.raises(TypeError):
#         Tool("x", "", Args, None)  # capability is mandatory

# def test_a_broken_observer_does_not_break_a_call():
#     class Broken:
#         def on_event(self, event):
#             raise RuntimeError("observer failure")

#     registry, *_ = setup()
#     result = asyncio.run(
#         registry.executor(("search",), observer=Broken()).call(
#             "search", {"query": "q"}
#         )
#     )

#     assert result == {"found": "q"}












import asyncio
from dataclasses import replace

import pytest
from pydantic import BaseModel, ConfigDict

from agentcore.errors import (
    ProviderError,
    ToolExecutionError,
    ToolInputError,
    ToolNotAllowed,
    ToolNotReadOnly,
    ToolResultError,
    ToolTimeoutError,
)
from agentcore.runner import AgentRunner
from agentcore.spec import AgentSpec
from agentcore.testing import FakeLLM
from agentcore.tools import Capability, Tool, ToolRegistry


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str


def setup(handler=None, **changes):
    calls, events = [], []

    async def default(args, deps):
        calls.append((args.query, deps))
        return {"found": args.query}

    class Observer:
        def on_event(self, event):
            events.append(event)

    registry = ToolRegistry()
    tool = Tool("search", "Search.", Args, handler or default, Capability.READ_ONLY)
    registry.register(replace(tool, **changes))
    return registry, registry.executor(("search",), "deps", observer=Observer()), calls, events


def call(executor, name="search", args=None):
    return asyncio.run(
        executor.call(
            name,
            {"query": "secret-value"} if args is None else args,
        )
    )


def test_success_passes_validated_args_and_deps():
    _, executor, calls, events = setup()
    assert call(executor) == {"found": "secret-value"}
    assert calls == [("secret-value", "deps")]
    assert [(r.name, r.status) for r in executor.records] == [("search", "ok")]
    assert (events[0].type, events[0].status) == ("tool_finished", "ok")


@pytest.mark.parametrize("allowed", [(), ("other",)])
def test_tool_outside_the_allow_list_is_denied(allowed):
    registry, _, calls, _ = setup()
    executor = registry.executor(allowed)
    with pytest.raises(ToolNotAllowed):
        call(executor)
    assert calls == [] and executor.records[0].status == "denied"


@pytest.mark.parametrize("capability", [Capability.SIDE_EFFECT, "read_only", None])
def test_only_the_read_only_capability_runs(capability):
    _, executor, calls, _ = setup(capability=capability)
    with pytest.raises(ToolNotReadOnly):
        call(executor)
    assert calls == []


def test_side_effect_tool_fails_the_run_before_the_llm_is_called():
    registry, *_ = setup(capability=Capability.SIDE_EFFECT)
    llm = FakeLLM()
    with pytest.raises(ToolNotReadOnly):
        asyncio.run(
            AgentRunner(llm, registry=registry).run(
                AgentSpec("a", "i", tools=("search",)),
                {},
            )
        )
    assert llm.calls == []


@pytest.mark.parametrize(
    "args",
    [{}, {"query": 1}, {"query": "secret-value", "sql": "x"}],
)
def test_invalid_arguments_are_rejected_without_echoing_values(args):
    _, executor, calls, _ = setup()
    with pytest.raises(ToolInputError) as error:
        call(executor, args=args)
    assert calls == [] and "secret-value" not in str(error.value)
    assert error.value.__suppress_context__


def test_handler_errors_are_wrapped_and_events_carry_no_data():
    async def broken(args, deps):
        raise KeyError(args.query)

    _, executor, _, events = setup(broken)
    with pytest.raises(ToolExecutionError) as error:
        call(executor)
    assert "secret-value" not in str(error.value)
    assert "secret-value" not in repr(events) + repr(executor.records)
    assert (events[0].status, events[0].error) == (
        "failed",
        "ToolExecutionError",
    )


def test_provider_errors_keep_their_type():
    async def unavailable(args, deps):
        raise ProviderError("down")

    _, executor, *_ = setup(unavailable)
    with pytest.raises(ProviderError):
        call(executor)


def test_timeout():
    async def slow(args, deps):
        await asyncio.sleep(5)

    _, executor, *_ = setup(slow, timeout=0.01)
    with pytest.raises(ToolTimeoutError):
        call(executor)
    assert executor.records[0].status == "timeout"


def test_a_handlers_own_timeout_is_an_ordinary_failure():
    async def inner(args, deps):
        raise TimeoutError

    _, executor, *_ = setup(inner)
    with pytest.raises(ToolExecutionError):
        call(executor)
    assert executor.records[0].status == "failed"


@pytest.mark.parametrize("result", [object(), float("nan"), {1, 2}])
def test_result_must_be_json(result):
    async def handler(args, deps):
        return result

    _, executor, *_ = setup(handler)
    with pytest.raises(ToolResultError):
        call(executor)


def test_registration_rules():
    class Loose(BaseModel):
        query: str

    registry, *_ = setup()
    with pytest.raises(ValueError, match="already"):
        registry.register(Tool("search", "", Args, None, Capability.READ_ONLY))
    with pytest.raises(ValueError, match="forbid"):
        registry.register(Tool("loose", "", Loose, None, Capability.READ_ONLY))
    with pytest.raises(TypeError):
        Tool("x", "", Args, None)  # capability is mandatory





# def test_a_broken_observer_does_not_break_a_call():
#     class Broken:
#         def on_event(self, event):
#             raise RuntimeError("observer failure")

#     registry, *_ = setup()
#     result = asyncio.run(
#         registry.executor(("search",), observer=Broken()).call(
#             "search",
#             {"query": "q"},
#         )
#     )

#     assert result == {"found": "q"}




def test_a_broken_observer_does_not_break_a_call():
    class Broken:
        def on_event(self, event):
            raise RuntimeError("observer failure")

    registry, *_ = setup()
    result = asyncio.run(
        registry.executor(("search",), observer=Broken()).call(
            "search",
            {"query": "q"},
        )
    )

    assert result == {"found": "q"}