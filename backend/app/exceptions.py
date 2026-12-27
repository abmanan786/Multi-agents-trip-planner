"""Custom exceptions. Each API error carries a safe message and an HTTP status."""


class TripMindError(Exception):
    """Base class for errors whose message is safe to show to the user."""

    status_code = 500
    code = "internal_error"

    def __init__(self, message: str, details: list[dict] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class PlanNotFoundError(TripMindError):
    status_code = 404
    code = "plan_not_found"


class InvalidTripError(TripMindError):
    status_code = 422
    code = "invalid_trip"


class DatasetError(TripMindError):
    """A JSON dataset is missing, unreadable or inconsistent."""

    status_code = 503
    code = "dataset_error"


class AgentOutputError(Exception):
    """An agent answered with invalid JSON, a wrong schema or an unknown ID."""


class LLMUnavailableError(Exception):
    """The AI provider cannot be used (key, quota, network or timeout)."""


class PlanCancelledError(Exception):
    """The trip was deleted while it was still being planned."""
