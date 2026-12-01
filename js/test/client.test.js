// Unit tests with a mocked fetch. No request leaves the machine.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

import {
  Client,
  StreamcloutError,
  MissingAPIKeyError,
  APIConnectionError,
  AuthenticationError,
  NotFoundError,
  RateLimitError,
  BadRequestError,
  ServerError,
  RAPIDAPI_BASE_URL,
  RAPIDAPI_HOST,
} from "../src/index.js";

// Real answers from the API docs' examples (frontend/src/content/apiExamples.mjs).
const DRAKE = {
  artist_id: "3TVXtAsR1Inumwj472S9r4",
  name: "Drake",
  monthly_listeners: 94654382,
  followers: 118347348,
  world_rank: 7,
  total_streams: 126687290262,
  top_city_1: "London",
};
const SCORPION = { album_id: "1ATL5GLyefJaxhQzSPVrLX", name: "Scorpion", total_streams: 12346678529 };
const RATE_HEADERS = { "X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "96", "X-RateLimit-Reset": "1764633600" };

/** A fake fetch that records each call and answers from a queue. */
function fakeFetch() {
  const calls = [];
  const answers = [];
  const fn = async (url, init) => {
    calls.push({ url, init });
    const answer = answers.shift();
    if (answer instanceof Error) throw answer;
    const { status, body, headers } = answer;
    const text = typeof body === "string" ? body : JSON.stringify(body);
    return new Response(text, { status, headers });
  };
  fn.calls = calls;
  fn.reply = (status, body, headers = {}) => answers.push({ status, body, headers });
  fn.fail = (err) => answers.push(err);
  fn.last = () => calls[calls.length - 1];
  fn.lastQuery = () => Object.fromEntries(new URL(fn.last().url).searchParams);
  return fn;
}

let http;
let sc;
beforeEach(() => {
  delete process.env.STREAMCLOUT_API_KEY;
  delete process.env.STREAMCLOUT_RAPIDAPI_KEY;
  http = fakeFetch();
  sc = new Client({ apiKey: "sc_test_key", fetch: http });
});

// ----- the key -----

test("key from options is sent as a Bearer token", async () => {
  http.reply(200, DRAKE, RATE_HEADERS);
  await sc.getArtist("x");
  assert.equal(http.last().init.headers.Authorization, "Bearer sc_test_key");
  assert.equal(http.last().init.method, "GET");
});

test("key from the environment", async () => {
  process.env.STREAMCLOUT_API_KEY = "sc_from_env";
  http.reply(200, DRAKE);
  await new Client({ fetch: http }).getArtist("x");
  assert.equal(http.last().init.headers.Authorization, "Bearer sc_from_env");
});

test("option wins over environment", async () => {
  process.env.STREAMCLOUT_API_KEY = "sc_from_env";
  http.reply(200, DRAKE);
  await new Client({ apiKey: "sc_opt", fetch: http }).getArtist("x");
  assert.equal(http.last().init.headers.Authorization, "Bearer sc_opt");
});

test("RapidAPI key goes through RapidAPI", async () => {
  http.reply(200, DRAKE);
  await new Client({ rapidApiKey: "rk", fetch: http }).getArtist("x");
  assert.equal(http.last().url, `${RAPIDAPI_BASE_URL}/api/v1/artists/x`);
  assert.equal(http.last().init.headers["X-RapidAPI-Key"], "rk");
  assert.equal(http.last().init.headers["X-RapidAPI-Host"], RAPIDAPI_HOST);
  assert.equal(http.last().init.headers.Authorization, undefined);
});

test("RapidAPI key from the environment", async () => {
  process.env.STREAMCLOUT_RAPIDAPI_KEY = "rk_env";
  http.reply(200, DRAKE);
  await new Client({ fetch: http }).getArtist("x");
  assert.equal(http.last().init.headers["X-RapidAPI-Key"], "rk_env");
});

test("missing key throws before any request", () => {
  assert.throws(() => new Client({ fetch: http }), MissingAPIKeyError);
  assert.equal(http.calls.length, 0);
});

test("the key is not exposed as a property", () => {
  assert.ok(!JSON.stringify(sc).includes("sc_test_key"));
  assert.ok(!Object.values(sc).some((v) => typeof v === "string" && v.includes("sc_test_key")));
});

// ----- each method's request -----

test("getArtist", async () => {
  http.reply(200, DRAKE, RATE_HEADERS);
  const artist = await sc.getArtist("3TVXtAsR1Inumwj472S9r4");
  assert.equal(http.last().url, "https://apiv2.streamclout.io/api/v1/artists/3TVXtAsR1Inumwj472S9r4");
  assert.equal(artist.monthly_listeners, 94654382);
  assert.deepEqual(sc.lastRateLimit, { limit: 100, remaining: 96, reset: 1764633600 });
});

test("getDiscography", async () => {
  http.reply(200, { artist_id: "a", albums: [], total: 0 });
  assert.equal((await sc.getDiscography("a")).total, 0);
  assert.ok(http.last().url.endsWith("/api/v1/artists/a/discography"));
});

test("getAlbum", async () => {
  http.reply(200, SCORPION);
  const album = await sc.getAlbum("1ATL5GLyefJaxhQzSPVrLX");
  assert.ok(http.last().url.endsWith("/api/v1/albums/1ATL5GLyefJaxhQzSPVrLX"));
  assert.equal(album.total_streams, 12346678529);
});

test("ids are escaped in the path", async () => {
  http.reply(200, DRAKE);
  await sc.getArtist("a/b?c");
  assert.ok(http.last().url.endsWith("/api/v1/artists/a%2Fb%3Fc"));
});

test("search sends q and limit", async () => {
  http.reply(200, { artists: [], albums: [], tracks: [{ track_id: "t", name: "Rich Flex", playcount: 900 }] });
  const result = await sc.search("Rich Flex", { limit: 5 });
  assert.deepEqual(http.lastQuery(), { q: "Rich Flex", limit: "5" });
  assert.equal(result.tracks[0].playcount, 900);
});

for (const [method, path] of [
  ["topArtists", "/api/v1/charts/artists"],
  ["topAlbums", "/api/v1/charts/albums"],
  ["topTracks", "/api/v1/charts/tracks"],
]) {
  test(`${method} defaults`, async () => {
    http.reply(200, { period: "7d", sort_by: "streams", tier: "all", total: 0 });
    await sc[method]();
    assert.equal(new URL(http.last().url).pathname, path);
    assert.deepEqual(http.lastQuery(), { period: "7d", sort_by: "streams", tier: "all", limit: "100" });
  });
}

test("chart options map sortBy to sort_by", async () => {
  http.reply(200, { tracks: [], period: "30d", sort_by: "percent", tier: "rising", total: 0 });
  await sc.topTracks({ period: "30d", sortBy: "percent", tier: "rising", limit: 500 });
  assert.deepEqual(http.lastQuery(), { period: "30d", sort_by: "percent", tier: "rising", limit: "500" });
});

test("rateLimit", async () => {
  http.reply(200, { tier: "free", limit: 100, used: 4, remaining: 96, reset: 1764633600 });
  assert.equal((await sc.rateLimit()).remaining, 96);
  assert.ok(http.last().url.endsWith("/api/v1/rate-limit"));
});

test("baseUrl override", async () => {
  http.reply(200, DRAKE);
  await new Client({ apiKey: "k", baseUrl: "http://localhost:8000/", fetch: http }).getArtist("x");
  assert.equal(http.last().url, "http://localhost:8000/api/v1/artists/x");
});

// ----- bad arguments fail without a request -----

for (const [name, call] of [
  ["period", (c) => c.topArtists({ period: "1d" })],
  ["sortBy", (c) => c.topArtists({ sortBy: "listeners" })],
  ["tier", (c) => c.topAlbums({ tier: "indie" })],
  ["limit 0", (c) => c.topTracks({ limit: 0 })],
  ["limit 501", (c) => c.topTracks({ limit: 501 })],
  ["empty q", (c) => c.search("")],
  ["search limit 101", (c) => c.search("x", { limit: 101 })],
  ["empty id", (c) => c.getArtist("")],
]) {
  test(`bad argument: ${name}`, () => {
    assert.throws(() => call(sc), (err) => err instanceof RangeError || err instanceof TypeError);
    assert.equal(http.calls.length, 0);
  });
}

// ----- errors -----

test("401 from the key check", async () => {
  http.reply(401, { detail: "Invalid API key" }, { "WWW-Authenticate": "Bearer" });
  await assert.rejects(sc.rateLimit(), (err) => {
    assert.ok(err instanceof AuthenticationError);
    assert.equal(err.status, 401);
    assert.match(err.message, /Invalid API key/);
    assert.match(err.message, /streamclout\.io\/api/);
    return true;
  });
});

test("404 carries code and request id", async () => {
  http.reply(404, {
    error: { code: "ARTIST_NOT_FOUND", message: "Artist with ID 'nope' was not found in our database", field: "artist_id" },
    request_id: "req_abc123",
    docs_url: "https://streamclout.io/api",
  });
  await assert.rejects(sc.getArtist("nope"), (err) => {
    assert.ok(err instanceof NotFoundError);
    assert.equal(err.code, "ARTIST_NOT_FOUND");
    assert.equal(err.requestId, "req_abc123");
    assert.match(err.message, /req_abc123/);
    return true;
  });
});

test("429 surfaces reset and retry-after", async () => {
  http.reply(
    429,
    { detail: "Rate limit exceeded" },
    { "X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1764633600", "Retry-After": "3600" },
  );
  await assert.rejects(sc.getArtist("x"), (err) => {
    assert.ok(err instanceof RateLimitError);
    assert.deepEqual([err.status, err.limit, err.reset, err.retryAfter], [429, 100, 1764633600, 3600]);
    assert.match(err.message, /retry in 3600 s/);
    return true;
  });
  assert.equal(sc.lastRateLimit.remaining, 0);
});

test("429 reads reset from the body when headers are missing", async () => {
  http.reply(429, { error: { code: "RATE_LIMIT_EXCEEDED", message: "over" }, limit: 100, used: 100, reset: 1764633600, retry_after: 60 });
  await assert.rejects(sc.getArtist("x"), (err) => {
    assert.deepEqual([err.reset, err.retryAfter, err.code], [1764633600, 60, "RATE_LIMIT_EXCEEDED"]);
    return true;
  });
});

test("422 validation detail is readable", async () => {
  http.reply(422, { detail: [{ loc: ["query", "limit"], msg: "Input should be less than or equal to 500" }] });
  await assert.rejects(sc.rateLimit(), (err) => err instanceof BadRequestError && /query\.limit: Input should be/.test(err.message));
});

test("503 is a server error with retry-after", async () => {
  http.reply(503, { error: { code: "SERVICE_UNAVAILABLE", message: "The database did not answer." } }, { "Retry-After": "5" });
  await assert.rejects(sc.topAlbums(), (err) => err instanceof ServerError && err.code === "SERVICE_UNAVAILABLE" && err.retryAfter === 5);
});

test("an error body that is not JSON", async () => {
  http.reply(502, "<html>Bad gateway</html>");
  await assert.rejects(sc.getAlbum("x"), (err) => err instanceof ServerError && /Bad gateway/.test(err.message));
});

test("network failure", async () => {
  http.fail(new TypeError("fetch failed"));
  await assert.rejects(sc.getAlbum("x"), (err) => err instanceof APIConnectionError && /fetch failed/.test(err.message));
});

test("timeout becomes a connection error", async () => {
  const slow = (url, init) =>
    new Promise((_, reject) => init.signal.addEventListener("abort", () => reject(Object.assign(new Error("aborted"), { name: "AbortError" }))));
  const client = new Client({ apiKey: "k", fetch: slow, timeoutMs: 10 });
  await assert.rejects(client.getAlbum("x"), (err) => err instanceof APIConnectionError && /no answer in 10 ms/.test(err.message));
});

test("all errors share one base", () => {
  for (const cls of [MissingAPIKeyError, APIConnectionError, AuthenticationError, NotFoundError, RateLimitError, ServerError, BadRequestError]) {
    assert.ok(cls.prototype instanceof StreamcloutError);
  }
  assert.equal(new NotFoundError("x", { status: 404 }).name, "NotFoundError");
});
