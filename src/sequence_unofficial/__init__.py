"""Unofficial client for the Sequence climbing-training web app. Not affiliated with Sequence."""

__version__ = "0.2.0a2"

from .client import PreparedRequest, Sequence  # noqa: E402
from .errors import (  # noqa: E402
    AuthenticationRequired,
    AuthError,
    BackupFailed,
    ConfirmationRequired,
    InvalidArgument,
    InvalidCredentials,
    NotFound,
    OutcomeUnknown,
    RateLimited,
    SequenceError,
    ServerError,
    SessionExpired,
    UnexpectedResponse,
    ValidationError,
    WritesDisabled,
)

__all__ = [
    "AuthError",
    "AuthenticationRequired",
    "BackupFailed",
    "ConfirmationRequired",
    "InvalidArgument",
    "InvalidCredentials",
    "NotFound",
    "OutcomeUnknown",
    "PreparedRequest",
    "RateLimited",
    "Sequence",
    "SequenceError",
    "ServerError",
    "SessionExpired",
    "UnexpectedResponse",
    "ValidationError",
    "WritesDisabled",
    "__version__",
]
