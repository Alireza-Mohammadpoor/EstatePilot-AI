class AgentCoreError(Exception):
    """Base class for errors raised by agentcore."""


class ProviderNotConfigured(AgentCoreError, RuntimeError):
    """Raised when an AI feature is used without a configured provider."""


class ProviderError(AgentCoreError, RuntimeError):
    pass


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
