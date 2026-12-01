"""A small client for the streamclout.io public API (v1).

Uses only the Python standard library.
"""

from __future__ import annotations

import json
import os
import socket
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from . import __version__
from .errors import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    MissingAPIKeyError,
    NotFoundError,
    RateLimitError,
    ServerError,
)
from .types import (
    Album,
    AlbumChart,
    Artist,
    ArtistChart,
    Discography,
    Period,
    RateLimitStatus,
    SearchResult,
    SortBy,
    Tier,
    TrackChart,
)

DEFAULT_BASE_URL = "https://apiv2.streamclout.io"
RAPIDAPI_HOST = "spotify-streams-play-counts-monthly-listeners-charts.p.rapidapi.com"
RAPIDAPI_BASE_URL = f"https://{RAPIDAPI_HOST}"
ENV_VAR = "STREAMCLOUT_API_KEY"
RAPIDAPI_ENV_VAR = "STREAMCLOUT_RAPIDAPI_KEY"

PERIODS = ("7d", "30d")
SORTS = ("streams", "percent", "growth")
TIERS = ("all", "icon", "superstar", "mainstream", "rising", "emerging")


@dataclass(frozen=True)
class RateLimitInfo:
    """The X-RateLimit-* headers of the last answer, when the API sent them."""

    limit: Optional[int]
    remaining: Optional[int]
    reset: Optional[int]  # Unix time when the next daily window starts


class Client:
    """Client for the streamclout.io API.

    Args:
        api_key: your streamclout.io API key (starts with "sc_"). If neither
            key is passed, the STREAMCLOUT_API_KEY environment variable is
            used. Get a free key at https://streamclout.io/api
        rapidapi_key: a RapidAPI key, if you bought a paid plan on RapidAPI.
            Requests then go through RapidAPI. The STREAMCLOUT_RAPIDAPI_KEY
            environment variable is read when no key is passed and
            STREAMCLOUT_API_KEY is not set.
        base_url: the API's address. Change it only for testing.
        timeout: seconds to wait for each request.

    Example:
        >>> from streamclout import Client
        >>> sc = Client()  # reads STREAMCLOUT_API_KEY
        >>> artist = sc.get_artist("3TVXtAsR1Inumwj472S9r4")
        >>> artist["monthly_listeners"]
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        rapidapi_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        if api_key is None and rapidapi_key is None:
            api_key = os.environ.get(ENV_VAR) or None
            if api_key is None:
                rapidapi_key = os.environ.get(RAPIDAPI_ENV_VAR) or None
        if api_key:
            self._auth_headers = {"Authorization": f"Bearer {api_key}"}
            default_base = DEFAULT_BASE_URL
        elif rapidapi_key:
            self._auth_headers = {"X-RapidAPI-Key": rapidapi_key, "X-RapidAPI-Host": RAPIDAPI_HOST}
            default_base = RAPIDAPI_BASE_URL
        else:
            raise MissingAPIKeyError(
                f"No API key. Pass api_key=... or set {ENV_VAR}. "
                "Get a free key (100 requests a day) at https://streamclout.io/api"
            )
        self.base_url = (base_url or default_base).rstrip("/")
        self.timeout = timeout
        self.last_rate_limit: Optional[RateLimitInfo] = None

    def __repr__(self) -> str:
        return f"Client(base_url={self.base_url!r})"

    # ----- Artists -----

    def get_artist(self, artist_id: str) -> Artist:
        """An artist's monthly listeners, followers, lifetime streams, world rank,
        top five cities and 7 and 30 day changes. artist_id is the Spotify artist ID."""
        return self._get(f"/api/v1/artists/{_path(artist_id, 'artist_id')}")

    def get_discography(self, artist_id: str) -> Discography:
        """An artist's albums, singles and compilations, each with its lifetime streams."""
        return self._get(f"/api/v1/artists/{_path(artist_id, 'artist_id')}/discography")

    # ----- Albums -----

    def get_album(self, album_id: str) -> Album:
        """An album's lifetime streams, streams gained and % change over 7 and 30 days.
        album_id is the Spotify album ID. The answer has no track list."""
        return self._get(f"/api/v1/albums/{_path(album_id, 'album_id')}")

    # ----- Search -----

    def search(self, q: str, *, limit: int = 25) -> SearchResult:
        """Search artists, albums and tracks by name. Each track carries its
        Spotify play count in `playcount`. limit (1-100) applies per category."""
        if not isinstance(q, str) or not q.strip():
            raise ValueError("q must be a non-empty string")
        _check_range("limit", limit, 1, 100)
        return self._get("/api/v1/search", {"q": q, "limit": limit})

    # ----- Charts -----

    def top_artists(
        self,
        *,
        period: Period = "7d",
        sort_by: SortBy = "streams",
        tier: Tier = "all",
        limit: int = 100,
    ) -> ArtistChart:
        """Artists ranked by streams gained (sort_by="streams") or growth % (sort_by="percent")."""
        return self._get("/api/v1/charts/artists", _chart_params(period, sort_by, tier, limit))

    def top_albums(
        self,
        *,
        period: Period = "7d",
        sort_by: SortBy = "streams",
        tier: Tier = "all",
        limit: int = 100,
    ) -> AlbumChart:
        """Albums ranked by streams gained or growth % in the period."""
        return self._get("/api/v1/charts/albums", _chart_params(period, sort_by, tier, limit))

    def top_tracks(
        self,
        *,
        period: Period = "7d",
        sort_by: SortBy = "streams",
        tier: Tier = "all",
        limit: int = 100,
    ) -> TrackChart:
        """Tracks ranked by streams gained or growth % in the period. Each row
        has the track's lifetime play count in `total_streams`."""
        return self._get("/api/v1/charts/tracks", _chart_params(period, sort_by, tier, limit))

    # ----- Usage -----

    def rate_limit(self) -> RateLimitStatus:
        """Your plan, daily limit, requests used and remaining, and the reset time.
        This call does not count against your quota."""
        return self._get("/api/v1/rate-limit")

    # ----- Internals -----

    def _get(self, path: str, params: Optional[Mapping[str, Any]] = None) -> Any:
        url = self.base_url + path
        if params:
            url += "?" + urlencode(params)
        request = Request(
            url,
            headers={
                **self._auth_headers,
                "Accept": "application/json",
                "User-Agent": f"streamclout-python/{__version__}",
            },
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                headers = dict(response.headers.items())
                raw = response.read()
                status = response.status
        except HTTPError as err:
            headers = dict(err.headers.items()) if err.headers else {}
            raw = err.read() or b""
            self.last_rate_limit = _rate_limit_info(headers)
            raise _error_for(err.code, raw, headers) from None
        except (URLError, socket.timeout, TimeoutError, ConnectionError) as err:
            reason = getattr(err, "reason", err)
            raise APIConnectionError(f"Could not reach {self.base_url}: {reason}") from err

        self.last_rate_limit = _rate_limit_info(headers)
        if status >= 400:  # urlopen raises HTTPError for these; kept for custom openers
            raise _error_for(status, raw, headers)
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError as err:
            raise APIError(
                "The API answered with something that is not JSON", status=status, headers=headers
            ) from err


def _path(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string (a Spotify ID)")
    return quote(value.strip(), safe="")


def _check_range(name: str, value: int, low: int, high: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be an integer from {low} to {high}, got {value!r}")


def _check_choice(name: str, value: str, choices: tuple) -> None:
    if value not in choices:
        raise ValueError(f"{name} must be one of {', '.join(choices)}; got {value!r}")


def _chart_params(period: str, sort_by: str, tier: str, limit: int) -> Dict[str, Any]:
    _check_choice("period", period, PERIODS)
    _check_choice("sort_by", sort_by, SORTS)
    _check_choice("tier", tier, TIERS)
    _check_range("limit", limit, 1, 500)
    return {"period": period, "sort_by": sort_by, "tier": tier, "limit": limit}


def _header(headers: Mapping[str, str], name: str) -> Optional[str]:
    lower = name.lower()
    for key, value in headers.items():
        if key.lower() == lower:
            return value
    return None


def _int_header(headers: Mapping[str, str], name: str) -> Optional[int]:
    value = _header(headers, name)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def _rate_limit_info(headers: Mapping[str, str]) -> Optional[RateLimitInfo]:
    info = RateLimitInfo(
        limit=_int_header(headers, "X-RateLimit-Limit"),
        remaining=_int_header(headers, "X-RateLimit-Remaining"),
        reset=_int_header(headers, "X-RateLimit-Reset"),
    )
    if info.limit is None and info.remaining is None and info.reset is None:
        return None
    return info


def _error_for(status: int, raw: bytes, headers: Mapping[str, str]) -> APIError:
    """Build the right error from an error answer.

    The API sends two shapes: {"error": {"code", "message"}, "request_id"} from
    the routes (404, 503, 500), and {"detail": ...} from the key check (401,
    429) and from parameter validation (422).
    """
    body: Any = None
    try:
        body = json.loads(raw.decode("utf-8")) if raw else None
    except ValueError:
        body = None

    code: Optional[str] = None
    request_id: Optional[str] = None
    message = ""
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            code = err.get("code")
            message = err.get("message") or ""
        detail = body.get("detail")
        if not message and isinstance(detail, str):
            message = detail
        elif not message and isinstance(detail, list):
            message = "; ".join(
                f"{'.'.join(str(p) for p in d.get('loc', []))}: {d.get('msg')}"
                if isinstance(d, dict) else str(d)
                for d in detail
            )
        request_id = body.get("request_id")
    if not message:
        message = raw.decode("utf-8", "replace")[:200] or f"HTTP {status}"

    common = dict(status=status, code=code, request_id=request_id, body=body, headers=headers)
    if status == 401:
        return AuthenticationError(
            message + " (check your key; get one at https://streamclout.io/api)", **common
        )
    if status == 404:
        return NotFoundError(message, **common)
    if status == 429:
        reset = _int_header(headers, "X-RateLimit-Reset")
        retry_after = _int_header(headers, "Retry-After")
        limit = _int_header(headers, "X-RateLimit-Limit")
        if isinstance(body, dict):
            reset = reset if reset is not None else body.get("reset")
            retry_after = retry_after if retry_after is not None else body.get("retry_after")
            limit = limit if limit is not None else body.get("limit")
        return RateLimitError(message, limit=limit, reset=reset, retry_after=retry_after, **common)
    if status in (400, 422):
        return BadRequestError(message, **common)
    if status >= 500:
        return ServerError(message, retry_after=_int_header(headers, "Retry-After"), **common)
    return APIError(message, **common)
