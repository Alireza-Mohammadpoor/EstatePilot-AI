class AgentCoreError(Exception):
    """Base class for errors raised by agentcore."""


class ProviderNotConfigured(AgentCoreError, RuntimeError):
    """Raised when an AI feature is used without a configured provider."""


class ProviderError(AgentCoreError, RuntimeError):
    pass
