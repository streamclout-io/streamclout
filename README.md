# streamclout: Spotify play counts and monthly listeners in Python and JavaScript

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/streamclout-io/streamclout/blob/main/examples/quickstart.ipynb) Try it in a notebook: install, paste a free key, run.

To get Spotify play counts in Python, run `pip install streamclout` and call `Client().search("song name")` (each track has `playcount`) or `Client().get_artist(artist_id)` (monthly listeners, followers, lifetime streams). Spotify's official Web API does not return play counts or monthly listeners, so these clients read them from the streamclout.io API instead, which has a free key for 100 requests a day at https://streamclout.io/api.

streamclout.io is independent and is not affiliated with, endorsed by, or connected to Spotify. All figures are daily snapshots, not real-time.

| Language | Install | Folder |
|----------|---------|--------|
| Python 3.9+ | `pip install streamclout` | [`python/`](python/) |
| JavaScript / TypeScript (Node 18+, Deno, Bun, workers) | `npm install streamclout` | [`js/`](js/) |

Both clients are small, typed, and have no dependencies.

## Python

```python
from streamclout import Client

sc = Client()  # reads the STREAMCLOUT_API_KEY environment variable
artist = sc.get_artist("3TVXtAsR1Inumwj472S9r4")  # Drake's Spotify artist ID
print(artist["name"], artist["monthly_listeners"], artist["total_streams"])
for track in sc.search("Rich Flex", limit=3)["tracks"]: print(track["name"], track["playcount"])
```

## JavaScript

```js
import { Client } from "streamclout";
const sc = new Client(); // reads the STREAMCLOUT_API_KEY environment variable
const artist = await sc.getArtist("3TVXtAsR1Inumwj472S9r4"); // Drake's Spotify artist ID
console.log(artist.name, artist.monthly_listeners, artist.total_streams);
for (const t of (await sc.search("Rich Flex", { limit: 3 })).tracks) console.log(t.name, t.playcount);
```

## Plain HTTP

```bash
curl -H "Authorization: Bearer $STREAMCLOUT_API_KEY" \
  "https://apiv2.streamclout.io/api/v1/artists/3TVXtAsR1Inumwj472S9r4"
```

## Why not the Spotify Web API?

Spotify's official Web API gives track, album and artist metadata, but it does not give a track's play count or an artist's monthly listeners. Those numbers show in the Spotify app only. streamclout.io records them once a day and serves them through a documented REST API with a free tier, so you do not need to scrape the app or call Spotify's private endpoints.

## What you can get

| Method (Python / JS) | Endpoint | What it gives |
|----------------------|----------|---------------|
| `get_artist` / `getArtist` | `GET /api/v1/artists/{artist_id}` | Monthly listeners, followers, lifetime streams, world rank, top 5 cities, % change over 7 and 30 days |
| `get_discography` / `getDiscography` | `GET /api/v1/artists/{artist_id}/discography` | Every album, single and compilation with its total streams |
| `get_album` / `getAlbum` | `GET /api/v1/albums/{album_id}` | Album total streams, streams gained and % change over 7 and 30 days |
| `search` | `GET /api/v1/search?q=` | Artists, albums and tracks by name; tracks carry `playcount` |
| `top_artists` / `topArtists` | `GET /api/v1/charts/artists` | Artists ranked by streams gained or growth % (7 or 30 days, by tier) |
| `top_albums` / `topAlbums` | `GET /api/v1/charts/albums` | Albums ranked the same way |
| `top_tracks` / `topTracks` | `GET /api/v1/charts/tracks` | Tracks ranked the same way, with lifetime play counts |
| `rate_limit` / `rateLimit` | `GET /api/v1/rate-limit` | Your usage today. Free: it does not count. |

IDs are Spotify's own: the part after `/artist/` or `/album/` in an `open.spotify.com` link.

## Limits and plans

| Plan | Price | Requests |
|------|-------|----------|
| Free | $0 | 100 a day |
| Pro | $14.99/mo | 1,000 a day |
| Ultra | $49.99/mo | 10,000 a day |
| Mega | $99.99/mo | 100,000 a day |

The daily window resets at 00:00 UTC. Paid plans are sold on [RapidAPI](https://rapidapi.com/streamclout-streamclout-default/api/spotify-streams-play-counts-monthly-listeners-charts); both clients accept a RapidAPI key too.

History is not included: the answers carry today's figures and their 7-day and 30-day changes. Day-by-day history arrays are not on the free tier, and the v1 endpoints do not return them. A missing value means the figure is not known, not a measured zero.

## Links

- API docs and free key: https://streamclout.io/api
- How to get Spotify play counts with an API: https://streamclout.io/blog/spotify-play-counts-api

## Tests

```bash
cd python && python3 -m venv .venv && .venv/bin/pip install -e '.[test]' && .venv/bin/pytest
cd js && npm test
```

The tests mock HTTP and need no key.

## License

MIT. See [LICENSE](LICENSE).
