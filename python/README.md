# streamclout (Python)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/streamclout-io/streamclout/blob/main/examples/quickstart.ipynb) Try it in a notebook: install, paste a free key, run.

To get Spotify play counts and monthly listeners in Python, install this package with `pip install streamclout` and call `Client().get_artist(artist_id)` or `Client().search("song name")`. Spotify's official Web API does not return play counts or monthly listeners; this client reads them from the streamclout.io API, with a free key for 100 requests a day from https://streamclout.io/api.

streamclout.io is independent and is not affiliated with, endorsed by, or connected to Spotify. All figures are daily snapshots, not real-time.

## Install

```bash
pip install streamclout
```

Python 3.9 or later. No dependencies: the client uses only the standard library.

## Example

```python
from streamclout import Client

sc = Client()  # reads the STREAMCLOUT_API_KEY environment variable
artist = sc.get_artist("3TVXtAsR1Inumwj472S9r4")  # Drake's Spotify artist ID
print(artist["name"], artist["monthly_listeners"], artist["total_streams"])
for track in sc.search("Rich Flex", limit=3)["tracks"]: print(track["name"], track["playcount"])
```

Get a key at https://streamclout.io/api, then:

```bash
export STREAMCLOUT_API_KEY=sc_your_key
```

You can also pass the key directly: `Client("sc_your_key")`. Do not put a key in code you commit.

## Where to find an ID

The IDs are Spotify's own. Copy them from a Spotify link:

- `https://open.spotify.com/artist/3TVXtAsR1Inumwj472S9r4` gives the artist ID `3TVXtAsR1Inumwj472S9r4`
- `https://open.spotify.com/album/1ATL5GLyefJaxhQzSPVrLX` gives the album ID `1ATL5GLyefJaxhQzSPVrLX`

Or find them by name with `search()`.

## Where the play counts are

| You want | Call | Field |
|----------|------|-------|
| One song's play count | `search("song name")` | `tracks[i]["playcount"]` |
| The most played songs right now | `top_tracks()` | `tracks[i]["total_streams"]`, `streams_gained` |
| An album's total streams | `get_album(album_id)` | `total_streams`, `streams_gained_7d`, `streams_gained_30d` |
| Every release of an artist with its streams | `get_discography(artist_id)` | `albums[i]["total_streams"]` |
| An artist's monthly listeners | `get_artist(artist_id)` | `monthly_listeners`, `followers`, `total_streams` |

There is no endpoint that looks up one track by its ID. Use `search()` or the charts.

## Methods

Every method returns the API's JSON as a plain `dict`. The keys are described by TypedDicts in `streamclout.types`, so your editor can complete them.

| Method | Endpoint | Returns |
|--------|----------|---------|
| `get_artist(artist_id)` | `GET /api/v1/artists/{artist_id}` | Monthly listeners, followers, lifetime streams, world rank, top 5 cities with listeners, % change over 7 and 30 days |
| `get_discography(artist_id)` | `GET /api/v1/artists/{artist_id}/discography` | The artist's albums, singles and compilations, each with `total_streams` |
| `get_album(album_id)` | `GET /api/v1/albums/{album_id}` | Album total streams, streams gained and % change over 7 and 30 days. No track list. |
| `search(q, limit=25)` | `GET /api/v1/search` | Matching `artists`, `albums` and `tracks` (with `playcount`). `limit` is 1 to 100 per category. |
| `top_artists(period="7d", sort_by="streams", tier="all", limit=100)` | `GET /api/v1/charts/artists` | Artists ranked by streams gained or growth % |
| `top_albums(...)` | `GET /api/v1/charts/albums` | Albums ranked the same way |
| `top_tracks(...)` | `GET /api/v1/charts/tracks` | Tracks ranked the same way |
| `rate_limit()` | `GET /api/v1/rate-limit` | Your plan, daily limit, requests used and remaining, reset time. Does not count against your quota. |

Chart options:

- `period`: `"7d"` or `"30d"`
- `sort_by`: `"streams"` (streams gained, the default) or `"percent"` (growth rate). `"growth"` is accepted and ranks like `"streams"`.
- `tier`: `"all"`, `"icon"` (100M+ monthly listeners), `"superstar"` (10M to 100M), `"mainstream"` (1M to 10M), `"rising"` (100K to 1M), `"emerging"` (under 100K)
- `limit`: 1 to 500

A bad option raises `ValueError` before any request is sent, so it does not use your quota.

After each call, `sc.last_rate_limit` holds the `X-RateLimit-*` headers of the answer (`limit`, `remaining`, `reset`).

## Errors

All errors are subclasses of `streamclout.StreamcloutError`.

| Error | When | Useful attributes |
|-------|------|-------------------|
| `MissingAPIKeyError` | No key passed and `STREAMCLOUT_API_KEY` not set | |
| `AuthenticationError` | 401: the key is missing, not valid, or revoked | `status`, `message` |
| `NotFoundError` | 404: no artist or album with that ID | `code` (`ARTIST_NOT_FOUND`, `ALBUM_NOT_FOUND`), `request_id` |
| `RateLimitError` | 429: the day's requests are used up | `reset` (Unix time), `retry_after` (seconds), `limit` |
| `BadRequestError` | 400 or 422: a parameter is not valid | `message` |
| `ServerError` | 5xx, for example 503 when the database did not answer | `retry_after` |
| `APIConnectionError` | The request did not reach the API | |

```python
import time
from streamclout import Client, RateLimitError, NotFoundError

sc = Client()
try:
    album = sc.get_album("1ATL5GLyefJaxhQzSPVrLX")
except NotFoundError:
    album = None
except RateLimitError as err:
    print(f"Limit reached. Next window in {err.retry_after} s (Unix time {err.reset}).")
```

## Limits and plans

| Plan | Price | Requests |
|------|-------|----------|
| Free | $0 | 100 a day |
| Pro | $14.99/mo | 1,000 a day |
| Ultra | $49.99/mo | 10,000 a day |
| Mega | $99.99/mo | 100,000 a day |

- The daily window resets at 00:00 UTC.
- Paid plans are sold on RapidAPI: https://rapidapi.com/streamclout-streamclout-default/api/spotify-streams-play-counts-monthly-listeners-charts. With a RapidAPI key, use `Client(rapidapi_key="...")` or set `STREAMCLOUT_RAPIDAPI_KEY`. Requests then go through RapidAPI.
- History is not included. The answers carry today's figures plus their 7-day and 30-day changes. Day-by-day history arrays are not on the free tier, and the v1 endpoints do not return them.
- A value of `None` means the figure is not known. It is not a measured zero. A `total_streams` of `0` also means there is no published count yet, not zero plays.
- `world_rank` is Spotify's own rank, which Spotify gives for its top 500 artists only.

## Links

- API docs and free key: https://streamclout.io/api
- How to get Spotify play counts with an API: https://streamclout.io/blog/spotify-play-counts-api
- JavaScript client: `npm install streamclout`

## License

MIT. See [LICENSE](LICENSE).
