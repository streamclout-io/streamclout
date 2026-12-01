"""Errors raised by the streamclout.io client."""

from __future__ import annotations

from typing import Any, Mapping, Optional


class StreamcloutError(Exception):
    """Base class for every error this package raises."""


class MissingAPIKeyError(StreamcloutError):
    """No API key was given and STREAMCLOUT_API_KEY is not set."""


class APIConnectionError(StreamcloutError):
    """The request did not reach the API, or no answer came back in time."""


class APIError(StreamcloutError):
    """The API answered with an error status.

    Attributes:
        status: HTTP status code.
        code: the API's error code, such as "ARTIST_NOT_FOUND", when it sends one.
        message: a readable message.
        request_id: the API's request id, when it sends one. Quote it in support requests.
        body: the decoded JSON body, or None.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int,
        code: Optional[str] = None,
        request_id: Optional[str] = None,
        body: Any = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.request_id = request_id
        self.body = body
        self.headers = dict(headers or {})

    def __str__(self) -> str:
        parts = [f"{self.status}"]
        if self.code:
            parts.append(self.code)
        text = f"[{' '.join(parts)}] {self.message}"
        if self.request_id:
            text += f" (request_id {self.request_id})"
        return text


class BadRequestError(APIError):
    """400 or 422: a parameter is missing or not valid."""


class AuthenticationError(APIError):
    """401: the API key is missing, not valid, or revoked."""


class NotFoundError(APIError):
    """404: no artist or album with that ID in the streamclout.io database."""


class RateLimitError(APIError):
    """429: the day's requests for your plan are used up.

    Attributes:
        limit: requests per day on your plan, when the API sends it.
        reset: Unix time (seconds) when the next daily window starts (00:00 UTC).
        retry_after: seconds to wait before the next request.
    """

    def __init__(
        self,
        message: str,
        *,
        limit: Optional[int] = None,
        reset: Optional[int] = None,
        retry_after: Optional[int] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.limit = limit
        self.reset = reset
        self.retry_after = retry_after

    def __str__(self) -> str:
        text = super().__str__()
        if self.retry_after is not None:
            text += f"; retry in {self.retry_after} s"
        if self.reset is not None:
            text += f" (resets at Unix time {self.reset})"
        return text


class ServerError(APIError):
    """5xx: the API failed or the database did not answer. Try again shortly.

    Attributes:
        retry_after: seconds to wait, when the API sends a Retry-After header.
    """

    def __init__(self, message: str, *, retry_after: Optional[int] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after
