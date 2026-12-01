# streamclout (JavaScript)

To get Spotify play counts and monthly listeners in JavaScript or TypeScript, install this package with `npm install streamclout` and call `new Client().getArtist(artistId)` or `new Client().search("song name")`. Spotify's official Web API does not return play counts or monthly listeners; this client reads them from the streamclout.io API, with a free key for 100 requests a day from https://streamclout.io/api.

streamclout.io is independent and is not affiliated with, endorsed by, or connected to Spotify. All figures are daily snapshots, not real-time.

## Install

```bash
npm install streamclout
```

ESM only, zero dependencies, types included. It uses the global `fetch`, so it runs on Node 18 or later, Deno, Bun and edge workers.

## Example

```js
import { Client } from "streamclout";
const sc = new Client(); // reads the STREAMCLOUT_API_KEY environment variable
const artist = await sc.getArtist("3TVXtAsR1Inumwj472S9r4"); // Drake's Spotify artist ID
console.log(artist.name, artist.monthly_listeners, artist.total_streams);
for (const t of (await sc.search("Rich Flex", { limit: 3 })).tracks) console.log(t.name, t.playcount);
```

Get a key at https://streamclout.io/api, then:

```bash
export STREAMCLOUT_API_KEY=sc_your_key
```

You can also pass the key directly: `new Client({ apiKey: "sc_your_key" })`. Do not put a key in code you commit.

### In the browser

The code itself runs in browsers (it only needs `fetch`). But a key in a public web page can be read by anyone who opens it, and the API does not accept cross-origin requests from other sites. Call the API from your server, a serverless function or an edge worker, and send your page only the figures it needs.

## Where to find an ID

The IDs are Spotify's own. Copy them from a Spotify link:

- `https://open.spotify.com/artist/3TVXtAsR1Inumwj472S9r4` gives the artist ID `3TVXtAsR1Inumwj472S9r4`
- `https://open.spotify.com/album/1ATL5GLyefJaxhQzSPVrLX` gives the album ID `1ATL5GLyefJaxhQzSPVrLX`

Or find them by name with `search()`.

## Where the play counts are

| You want | Call | Field |
|----------|------|-------|
| One song's play count | `search("song name")` | `tracks[i].playcount` |
| The most played songs right now | `topTracks()` | `tracks[i].total_streams`, `streams_gained` |
| An album's total streams | `getAlbum(albumId)` | `total_streams`, `streams_gained_7d`, `streams_gained_30d` |
| Every release of an artist with its streams | `getDiscography(artistId)` | `albums[i].total_streams` |
| An artist's monthly listeners | `getArtist(artistId)` | `monthly_listeners`, `followers`, `total_streams` |

There is no endpoint that looks up one track by its ID. Use `search()` or the charts.

## Methods

Every method returns a Promise of the API's JSON. The response keys keep the API's snake_case names. Types for every response are in `index.d.ts`.

| Method | Endpoint | Returns |
|--------|----------|---------|
| `getArtist(artistId)` | `GET /api/v1/artists/{artist_id}` | Monthly listeners, followers, lifetime streams, world rank, top 5 cities with listeners, % change over 7 and 30 days |
| `getDiscography(artistId)` | `GET /api/v1/artists/{artist_id}/discography` | The artist's albums, singles and compilations, each with `total_streams` |
| `getAlbum(albumId)` | `GET /api/v1/albums/{album_id}` | Album total streams, streams gained and % change over 7 and 30 days. No track list. |
| `search(q, { limit = 25 })` | `GET /api/v1/search` | Matching `artists`, `albums` and `tracks` (with `playcount`). `limit` is 1 to 100 per category. |
| `topArtists({ period, sortBy, tier, limit })` | `GET /api/v1/charts/artists` | Artists ranked by streams gained or growth % |
| `topAlbums({ ... })` | `GET /api/v1/charts/albums` | Albums ranked the same way |
| `topTracks({ ... })` | `GET /api/v1/charts/tracks` | Tracks ranked the same way |
| `rateLimit()` | `GET /api/v1/rate-limit` | Your plan, daily limit, requests used and remaining, reset time. Does not count against your quota. |

Chart options (all optional):

- `period`: `"7d"` (default) or `"30d"`
- `sortBy`: `"streams"` (streams gained, the default) or `"percent"` (growth rate). `"growth"` is accepted and ranks like `"streams"`.
- `tier`: `"all"` (default), `"icon"` (100M+ monthly listeners), `"superstar"` (10M to 100M), `"mainstream"` (1M to 10M), `"rising"` (100K to 1M), `"emerging"` (under 100K)
- `limit`: 1 to 500, default 100

A bad option throws a `RangeError` or `TypeError` before any request is sent, so it does not use your quota.

After each call, `sc.lastRateLimit` holds the `X-RateLimit-*` headers of the answer (`limit`, `remaining`, `reset`).

Client options: `apiKey`, `rapidApiKey`, `baseUrl`, `timeoutMs` (default 30000) and `fetch` (your own fetch, for tests or proxies).

## Errors

All errors extend `StreamcloutError`.

| Error | When | Useful properties |
|-------|------|-------------------|
| `MissingAPIKeyError` | No key passed and `STREAMCLOUT_API_KEY` not set | |
| `AuthenticationError` | 401: the key is missing, not valid, or revoked | `status`, `message` |
| `NotFoundError` | 404: no artist or album with that ID | `code` (`ARTIST_NOT_FOUND`, `ALBUM_NOT_FOUND`), `requestId` |
| `RateLimitError` | 429: the day's requests are used up | `reset` (Unix time), `retryAfter` (seconds), `limit` |
| `BadRequestError` | 400 or 422: a parameter is not valid | `message` |
| `ServerError` | 5xx, for example 503 when the database did not answer | `retryAfter` |
| `APIConnectionError` | The request did not reach the API, or timed out | `cause` |

```js
import { Client, NotFoundError, RateLimitError } from "streamclout";

const sc = new Client();
try {
  const album = await sc.getAlbum("1ATL5GLyefJaxhQzSPVrLX");
  console.log(album.name, album.total_streams);
} catch (err) {
  if (err instanceof RateLimitError) console.log(`Limit reached. Next window in ${err.retryAfter} s.`);
  else if (err instanceof NotFoundError) console.log("No album with that ID.");
  else throw err;
}
```

## Limits and plans

| Plan | Price | Requests |
|------|-------|----------|
| Free | $0 | 100 a day |
| Pro | $14.99/mo | 1,000 a day |
| Ultra | $49.99/mo | 10,000 a day |
| Mega | $99.99/mo | 100,000 a day |

- The daily window resets at 00:00 UTC.
- Paid plans are sold on RapidAPI: https://rapidapi.com/streamclout-streamclout-default/api/spotify-streams-play-counts-monthly-listeners-charts. With a RapidAPI key, use `new Client({ rapidApiKey: "..." })` or set `STREAMCLOUT_RAPIDAPI_KEY`. Requests then go through RapidAPI.
- History is not included. The answers carry today's figures plus their 7-day and 30-day changes. Day-by-day history arrays are not on the free tier, and the v1 endpoints do not return them.
- A value of `null` means the figure is not known. It is not a measured zero. A `total_streams` of `0` also means there is no published count yet, not zero plays.
- `world_rank` is Spotify's own rank, which Spotify gives for its top 500 artists only.

## Links

- API docs and free key: https://streamclout.io/api
- How to get Spotify play counts with an API: https://streamclout.io/blog/spotify-play-counts-api
- Python client: `pip install streamclout`

## License

MIT. See [LICENSE](LICENSE).
