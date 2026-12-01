"""Unit tests with mocked HTTP. No request leaves the machine."""

from __future__ import annotations

import io
import json
from email.message import Message
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

import pytest

import streamclout
from streamclout import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    Client,
    MissingAPIKeyError,
    NotFoundError,
    RateLimitError,
    ServerError,
)

# Real answers from the API docs' examples (frontend/src/content/apiExamples.mjs).
DRAKE = {
    "artist_id": "3TVXtAsR1Inumwj472S9r4",
    "name": "Drake",
    "monthly_listeners": 94654382,
    "followers": 118347348,
    "world_rank": 7,
    "total_streams": 126687290262,
    "listeners_pct_change_7d": -0.26,
    "top_city_1": "London",
    "top_city_1_listeners": 1950087,
}
SCORPION = {
    "album_id": "1ATL5GLyefJaxhQzSPVrLX",
    "name": "Scorpion",
    "artist_name": "Drake",
    "total_streams": 12346678529,
    "streams_gained_7d": 18933014,
}
RATE_HEADERS = {"X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "96", "X-RateLimit-Reset": "1764633600"}


def _headers(values: Dict[str, str]) -> Message:
    msg = Message()
    for key, value in values.items():
        msg[key] = value
    return msg


class FakeResponse:
    def __init__(self, status: int, body: Any, headers: Dict[str, str]):
        self.status = status
        self._raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.headers = _headers(headers)

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeHTTP:
    """Stands in for urllib.request.urlopen and records each request."""

    def __init__(self) -> None:
        self.requests: List[Any] = []
        self.answers: List[Any] = []

    def reply(self, status: int, body: Any, headers: Optional[Dict[str, str]] = None) -> None:
        self.answers.append((status, body, headers or {}))

    def fail(self, exc: Exception) -> None:
        self.answers.append(exc)

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        status, body, headers = answer
        if status >= 400:
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            raise HTTPError(request.full_url, status, "error", _headers(headers), io.BytesIO(raw))
        return FakeResponse(status, body, headers)

    @property
    def last(self):
        return self.requests[-1]

    def last_query(self) -> Dict[str, List[str]]:
        return parse_qs(urlparse(self.last.full_url).query)


@pytest.fixture
def http(monkeypatch) -> FakeHTTP:
    fake = FakeHTTP()
    monkeypatch.setattr("streamclout.client.urlopen", fake)
    return fake


@pytest.fixture
def sc(monkeypatch) -> Client:
    monkeypatch.delenv("STREAMCLOUT_API_KEY", raising=False)
    return Client("sc_test_key")


# ----- the key -----


def test_key_from_argument_is_sent_as_bearer(http, sc):
    http.reply(200, DRAKE, RATE_HEADERS)
    sc.get_artist("3TVXtAsR1Inumwj472S9r4")
    assert http.last.get_header("Authorization") == "Bearer sc_test_key"
    assert http.last.get_header("User-agent") == f"streamclout-python/{streamclout.__version__}"


def test_key_from_environment(http, monkeypatch):
    monkeypatch.setenv("STREAMCLOUT_API_KEY", "sc_from_env")
    http.reply(200, DRAKE)
    Client().get_artist("x")
    assert http.last.get_header("Authorization") == "Bearer sc_from_env"


def test_argument_wins_over_environment(http, monkeypatch):
    monkeypatch.setenv("STREAMCLOUT_API_KEY", "sc_from_env")
    http.reply(200, DRAKE)
    Client("sc_arg").get_artist("x")
    assert http.last.get_header("Authorization") == "Bearer sc_arg"


def test_rapidapi_key_goes_through_rapidapi(http, monkeypatch):
    monkeypatch.delenv("STREAMCLOUT_API_KEY", raising=False)
    http.reply(200, DRAKE)
    Client(rapidapi_key="rk").get_artist("x")
    assert http.last.full_url == f"{streamclout.RAPIDAPI_BASE_URL}/api/v1/artists/x"
    assert http.last.get_header("X-rapidapi-key") == "rk"
    assert http.last.get_header("X-rapidapi-host") == streamclout.RAPIDAPI_HOST
    assert http.last.get_header("Authorization") is None


def test_rapidapi_key_from_environment(http, monkeypatch):
    monkeypatch.delenv("STREAMCLOUT_API_KEY", raising=False)
    monkeypatch.setenv("STREAMCLOUT_RAPIDAPI_KEY", "rk_env")
    http.reply(200, DRAKE)
    Client().get_artist("x")
    assert http.last.get_header("X-rapidapi-key") == "rk_env"


def test_missing_key_fails_before_any_request(monkeypatch):
    monkeypatch.delenv("STREAMCLOUT_API_KEY", raising=False)
    monkeypatch.delenv("STREAMCLOUT_RAPIDAPI_KEY", raising=False)
    with pytest.raises(MissingAPIKeyError, match="STREAMCLOUT_API_KEY"):
        Client()


def test_repr_does_not_show_the_key(sc):
    assert "sc_test_key" not in repr(sc)


# ----- each method's request -----


def test_get_artist(http, sc):
    http.reply(200, DRAKE, RATE_HEADERS)
    artist = sc.get_artist("3TVXtAsR1Inumwj472S9r4")
    assert http.last.full_url == "https://apiv2.streamclout.io/api/v1/artists/3TVXtAsR1Inumwj472S9r4"
    assert http.last.get_method() == "GET"
    assert artist["monthly_listeners"] == 94654382
    assert sc.last_rate_limit == streamclout.RateLimitInfo(limit=100, remaining=96, reset=1764633600)


def test_get_discography(http, sc):
    http.reply(200, {"artist_id": "a", "albums": [], "total": 0})
    assert sc.get_discography("a")["total"] == 0
    assert http.last.full_url.endswith("/api/v1/artists/a/discography")


def test_get_album(http, sc):
    http.reply(200, SCORPION)
    album = sc.get_album("1ATL5GLyefJaxhQzSPVrLX")
    assert http.last.full_url.endswith("/api/v1/albums/1ATL5GLyefJaxhQzSPVrLX")
    assert album["total_streams"] == 12346678529


def test_ids_are_escaped_in_the_path(http, sc):
    http.reply(200, DRAKE)
    sc.get_artist("a/b?c")
    assert http.last.full_url.endswith("/api/v1/artists/a%2Fb%3Fc")


def test_search_sends_query_and_limit(http, sc):
    http.reply(200, {"artists": [], "albums": [], "tracks": [{"track_id": "t", "name": "Rich Flex", "playcount": 900}]})
    result = sc.search("Rich Flex", limit=5)
    assert http.last_query() == {"q": ["Rich Flex"], "limit": ["5"]}
    assert result["tracks"][0]["playcount"] == 900


@pytest.mark.parametrize(
    "method, path",
    [("top_artists", "/api/v1/charts/artists"), ("top_albums", "/api/v1/charts/albums"), ("top_tracks", "/api/v1/charts/tracks")],
)
def test_charts_defaults(http, sc, method, path):
    http.reply(200, {"period": "7d", "sort_by": "streams", "tier": "all", "total": 0})
    getattr(sc, method)()
    assert urlparse(http.last.full_url).path == path
    assert http.last_query() == {"period": ["7d"], "sort_by": ["streams"], "tier": ["all"], "limit": ["100"]}


def test_chart_options(http, sc):
    http.reply(200, {"tracks": [], "period": "30d", "sort_by": "percent", "tier": "rising", "total": 0})
    sc.top_tracks(period="30d", sort_by="percent", tier="rising", limit=500)
    assert http.last_query() == {"period": ["30d"], "sort_by": ["percent"], "tier": ["rising"], "limit": ["500"]}


def test_rate_limit(http, sc):
    http.reply(200, {"tier": "free", "limit": 100, "used": 4, "remaining": 96, "reset": 1764633600})
    assert sc.rate_limit()["remaining"] == 96
    assert http.last.full_url.endswith("/api/v1/rate-limit")


def test_base_url_override(http):
    http.reply(200, DRAKE)
    Client("k", base_url="http://localhost:8000/").get_artist("x")
    assert http.last.full_url == "http://localhost:8000/api/v1/artists/x"


# ----- bad arguments fail without a request -----


@pytest.mark.parametrize(
    "call",
    [
        lambda sc: sc.top_artists(period="1d"),
        lambda sc: sc.top_artists(sort_by="listeners"),
        lambda sc: sc.top_albums(tier="indie"),
        lambda sc: sc.top_tracks(limit=0),
        lambda sc: sc.top_tracks(limit=501),
        lambda sc: sc.search(""),
        lambda sc: sc.search("x", limit=101),
        lambda sc: sc.get_artist(""),
    ],
)
def test_bad_arguments_raise_value_error(http, sc, call):
    with pytest.raises(ValueError):
        call(sc)
    assert http.requests == []


# ----- errors -----


def test_401_from_the_key_check(http, sc):
    http.reply(401, {"detail": "Invalid API key"}, {"WWW-Authenticate": "Bearer", "X-RateLimit-Limit": "100"})
    with pytest.raises(AuthenticationError) as info:
        sc.rate_limit()
    assert info.value.status == 401
    assert "Invalid API key" in str(info.value)
    assert "streamclout.io/api" in str(info.value)


def test_404_carries_code_and_request_id(http, sc):
    http.reply(
        404,
        {
            "error": {"code": "ARTIST_NOT_FOUND", "message": "Artist with ID 'nope' was not found in our database", "field": "artist_id"},
            "request_id": "req_abc123",
            "docs_url": "https://streamclout.io/api",
        },
    )
    with pytest.raises(NotFoundError) as info:
        sc.get_artist("nope")
    err = info.value
    assert (err.status, err.code, err.request_id) == (404, "ARTIST_NOT_FOUND", "req_abc123")
    assert "req_abc123" in str(err)


def test_429_surfaces_reset_and_retry_after(http, sc):
    http.reply(
        429,
        {"detail": "Rate limit exceeded"},
        {"X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1764633600", "Retry-After": "3600"},
    )
    with pytest.raises(RateLimitError) as info:
        sc.get_artist("x")
    err = info.value
    assert (err.status, err.limit, err.reset, err.retry_after) == (429, 100, 1764633600, 3600)
    assert "retry in 3600 s" in str(err)
    assert sc.last_rate_limit.remaining == 0


def test_429_reads_reset_from_body_when_headers_are_missing(http, sc):
    http.reply(
        429,
        {"error": {"code": "RATE_LIMIT_EXCEEDED", "message": "over"}, "limit": 100, "used": 100, "reset": 1764633600, "retry_after": 60},
    )
    with pytest.raises(RateLimitError) as info:
        sc.get_artist("x")
    assert (info.value.reset, info.value.retry_after, info.value.code) == (1764633600, 60, "RATE_LIMIT_EXCEEDED")


def test_422_validation_detail_is_readable(http, sc):
    http.reply(422, {"detail": [{"loc": ["query", "limit"], "msg": "Input should be less than or equal to 500"}]})
    with pytest.raises(BadRequestError, match="query.limit: Input should be"):
        sc.rate_limit()


def test_503_is_a_server_error_with_retry_after(http, sc):
    http.reply(503, {"error": {"code": "SERVICE_UNAVAILABLE", "message": "The database did not answer. Try again shortly."}}, {"Retry-After": "5"})
    with pytest.raises(ServerError) as info:
        sc.top_albums()
    assert (info.value.code, info.value.retry_after) == ("SERVICE_UNAVAILABLE", 5)


def test_error_body_that_is_not_json(http, sc):
    http.reply(502, b"<html>Bad gateway</html>")
    with pytest.raises(ServerError, match="Bad gateway"):
        sc.get_album("x")


def test_network_failure(http, sc):
    http.fail(URLError("Name or service not known"))
    with pytest.raises(APIConnectionError, match="Name or service not known"):
        sc.get_album("x")


def test_all_errors_share_one_base():
    for cls in (MissingAPIKeyError, APIConnectionError, AuthenticationError, NotFoundError, RateLimitError, ServerError, BadRequestError):
        assert issubclass(cls, streamclout.StreamcloutError)
