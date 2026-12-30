class AgentCoreError(Exception):
    """Base class for errors raised by agentcore."""


class ProviderNotConfigured(AgentCoreError, RuntimeError):
    """Raised when an AI feature is used without a configured provider."""


class ProviderError(AgentCoreError, RuntimeError):
    """A failed provider call. `retryable` says whether repeating the same request may succeed."""

    def __init__(self, message: str = "", *, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class ProviderTimeoutError(ProviderError):
    def __init__(self, message: str = "Provider request timed out", *, retryable: bool = True):
        super().__init__(message, retryable=retryable)


class RunTimeoutError(AgentCoreError, TimeoutError):
    """A whole agent run exceeded its deadline."""


class ToolError(AgentCoreError):
    """Base class for tool registry and execution errors."""


class ToolNotAllowed(ToolError, PermissionError):
    pass


class ToolNotReadOnly(ToolNotAllowed):
    pass


class ToolInputError(ToolError, ValueError):
    pass


class ToolExecutionError(ToolError, RuntimeError):
    pass


class ToolTimeoutError(ToolExecutionError):
    pass


class ToolResultError(ToolExecutionError):
    pass
