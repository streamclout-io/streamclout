"""streamclout: get Spotify play counts, monthly listeners and charts from the
streamclout.io API.

    from streamclout import Client
    sc = Client()  # reads STREAMCLOUT_API_KEY
    print(sc.get_artist("3TVXtAsR1Inumwj472S9r4")["monthly_listeners"])

streamclout.io is independent and not affiliated with Spotify. Figures are
daily snapshots, not real-time.
"""

__version__ = "0.1.0"

from .client import DEFAULT_BASE_URL, RAPIDAPI_BASE_URL, RAPIDAPI_HOST, Client, RateLimitInfo  # noqa: E402
from .errors import (  # noqa: E402
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    MissingAPIKeyError,
    NotFoundError,
    RateLimitError,
    ServerError,
    StreamcloutError,
)

__all__ = [
    "__version__",
    "Client",
    "DEFAULT_BASE_URL",
    "RAPIDAPI_BASE_URL",
    "RAPIDAPI_HOST",
    "RateLimitInfo",
    "StreamcloutError",
    "MissingAPIKeyError",
    "APIConnectionError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
]
