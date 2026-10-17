"""Typed failures of an LLM call. Each maps to a different task outcome (SYS-1, SYS-3)."""


class LLMError(Exception):
    """Base class for every failure raised by `medivade.llm`."""


class MissingCredential(LLMError):
    def __init__(self, env_var: str) -> None:
        super().__init__(f"environment variable {env_var} is not set")
        self.env_var = env_var


class RequestTooLarge(LLMError):
    """The estimated input exceeds the engine's request ceiling (SYS-4). Never truncated."""

    def __init__(self, estimated_tokens: int, ceiling: int) -> None:
        super().__init__(f"estimated {estimated_tokens} input tokens > ceiling {ceiling}")
        self.estimated_tokens = estimated_tokens
        self.ceiling = ceiling


class BudgetExceeded(LLMError):
    """A paid call would pass a spend ceiling (GRD-3). The run must stop."""


class TransportError(LLMError):
    def __init__(self, message: str, *, retryable: bool, status: int | None) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.status = status


class InfraUnavailable(LLMError):
    """Transport retries are exhausted; the task ends in `error_infra` and is re-run."""


class RequestRejected(LLMError):
    """The provider refused the request itself (4xx other than 429): a harness bug."""


class ModelOutputError(LLMError):
    """The model's output cannot be parsed, e.g. tool arguments that are not a JSON object."""
