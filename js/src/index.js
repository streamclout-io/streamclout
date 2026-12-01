// A small client for the streamclout.io public API (v1).
// Zero dependencies. Uses the global fetch: Node 18+, Deno, Bun, workers, browsers.
// Types: index.d.ts next to this file.

export const VERSION = "0.1.0";
export const DEFAULT_BASE_URL = "https://apiv2.streamclout.io";
export const RAPIDAPI_HOST = "spotify-streams-play-counts-monthly-listeners-charts.p.rapidapi.com";
export const RAPIDAPI_BASE_URL = `https://${RAPIDAPI_HOST}`;
export const ENV_VAR = "STREAMCLOUT_API_KEY";
export const RAPIDAPI_ENV_VAR = "STREAMCLOUT_RAPIDAPI_KEY";

const PERIODS = ["7d", "30d"];
const SORTS = ["streams", "percent", "growth"];
const TIERS = ["all", "icon", "superstar", "mainstream", "rising", "emerging"];

// ----- Errors -----

/** Base class for every error this package throws. */
export class StreamcloutError extends Error {
  constructor(message) {
    super(message);
    this.name = new.target.name;
  }
}

/** No API key was given and STREAMCLOUT_API_KEY is not set. */
export class MissingAPIKeyError extends StreamcloutError {}

/** The request did not reach the API, or no answer came back in time. */
export class APIConnectionError extends StreamcloutError {
  constructor(message, { cause } = {}) {
    super(message);
    if (cause !== undefined) this.cause = cause;
  }
}

/** The API answered with an error status. */
export class APIError extends StreamcloutError {
  constructor(message, { status, code = null, requestId = null, body = null, headers = {} } = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.body = body;
    this.headers = headers;
  }
}

/** 400 or 422: a parameter is missing or not valid. */
export class BadRequestError extends APIError {}

/** 401: the API key is missing, not valid, or revoked. */
export class AuthenticationError extends APIError {}

/** 404: no artist or album with that ID in the streamclout.io database. */
export class NotFoundError extends APIError {}

/** 429: the day's requests for your plan are used up. */
export class RateLimitError extends APIError {
  constructor(message, { limit = null, reset = null, retryAfter = null, ...rest } = {}) {
    super(message, rest);
    /** Requests per day on your plan. */
    this.limit = limit;
    /** Unix time (seconds) when the next daily window starts (00:00 UTC). */
    this.reset = reset;
    /** Seconds to wait before the next request. */
    this.retryAfter = retryAfter;
  }
}

/** 5xx: the API failed or the database did not answer. Try again shortly. */
export class ServerError extends APIError {
  constructor(message, { retryAfter = null, ...rest } = {}) {
    super(message, rest);
    this.retryAfter = retryAfter;
  }
}

// ----- Client -----

export class Client {
  #authHeaders;
  #fetch;

  /** See ClientOptions in index.d.ts: apiKey, rapidApiKey, baseUrl, timeoutMs, fetch. */
  constructor(options = {}) {
    let { apiKey, rapidApiKey } = options;
    if (apiKey == null && rapidApiKey == null) {
      apiKey = readEnv(ENV_VAR);
      if (!apiKey) rapidApiKey = readEnv(RAPIDAPI_ENV_VAR);
    }
    let defaultBase;
    if (apiKey) {
      this.#authHeaders = { Authorization: `Bearer ${apiKey}` };
      defaultBase = DEFAULT_BASE_URL;
    } else if (rapidApiKey) {
      this.#authHeaders = { "X-RapidAPI-Key": rapidApiKey, "X-RapidAPI-Host": RAPIDAPI_HOST };
      defaultBase = RAPIDAPI_BASE_URL;
    } else {
      throw new MissingAPIKeyError(
        `No API key. Pass { apiKey } or set ${ENV_VAR}. ` +
          "Get a free key (100 requests a day) at https://streamclout.io/api",
      );
    }
    this.baseUrl = (options.baseUrl || defaultBase).replace(/\/+$/, "");
    this.timeoutMs = options.timeoutMs ?? 30000;
    this.#fetch = options.fetch || globalThis.fetch;
    if (typeof this.#fetch !== "function") {
      throw new StreamcloutError("No fetch available. Use Node 18 or later, or pass { fetch }.");
    }
    /** The X-RateLimit-* headers of the last answer, or null. */
    this.lastRateLimit = null;
  }

  /** An artist's monthly listeners, followers, lifetime streams, world rank, top cities, 7 and 30 day changes. */
  getArtist(artistId) {
    return this.#get(`/api/v1/artists/${pathId(artistId, "artistId")}`);
  }

  /** An artist's albums, singles and compilations, each with its lifetime streams. */
  getDiscography(artistId) {
    return this.#get(`/api/v1/artists/${pathId(artistId, "artistId")}/discography`);
  }

  /** An album's lifetime streams, streams gained and % change over 7 and 30 days. No track list. */
  getAlbum(albumId) {
    return this.#get(`/api/v1/albums/${pathId(albumId, "albumId")}`);
  }

  /** Search artists, albums and tracks by name. Each track has its Spotify play count in `playcount`. */
  search(q, { limit = 25 } = {}) {
    if (typeof q !== "string" || !q.trim()) throw new TypeError("q must be a non-empty string");
    checkRange("limit", limit, 1, 100);
    return this.#get("/api/v1/search", { q, limit });
  }

  /** Artists ranked by streams gained (sortBy "streams") or growth % (sortBy "percent"). */
  topArtists(options) {
    return this.#get("/api/v1/charts/artists", chartParams(options));
  }

  /** Albums ranked by streams gained or growth % in the period. */
  topAlbums(options) {
    return this.#get("/api/v1/charts/albums", chartParams(options));
  }

  /** Tracks ranked by streams gained or growth %. `total_streams` is each track's lifetime play count. */
  topTracks(options) {
    return this.#get("/api/v1/charts/tracks", chartParams(options));
  }

  /** Your plan, daily limit, requests used and remaining, and the reset time. Free: not counted. */
  rateLimit() {
    return this.#get("/api/v1/rate-limit");
  }

  async #get(path, params) {
    let url = this.baseUrl + path;
    if (params) url += "?" + new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)]));

    const controller = typeof AbortController === "function" ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), this.timeoutMs) : null;
    let response;
    let text;
    try {
      response = await this.#fetch(url, {
        method: "GET",
        headers: { ...this.#authHeaders, Accept: "application/json" },
        signal: controller ? controller.signal : undefined,
      });
      text = await response.text();
    } catch (err) {
      const why = err && err.name === "AbortError" ? `no answer in ${this.timeoutMs} ms` : String(err && err.message ? err.message : err);
      throw new APIConnectionError(`Could not reach ${this.baseUrl}: ${why}`, { cause: err });
    } finally {
      if (timer) clearTimeout(timer);
    }

    const headers = headersToObject(response.headers);
    this.lastRateLimit = rateLimitInfo(headers);
    if (!response.ok) throw errorFor(response.status, text, headers);
    try {
      return JSON.parse(text);
    } catch {
      throw new APIError("The API answered with something that is not JSON", { status: response.status, headers });
    }
  }
}

// ----- Helpers -----

function readEnv(name) {
  try {
    // eslint-disable-next-line no-undef
    return typeof process !== "undefined" && process.env ? process.env[name] || undefined : undefined;
  } catch {
    return undefined;
  }
}

function pathId(value, name) {
  if (typeof value !== "string" || !value.trim()) {
    throw new TypeError(`${name} must be a non-empty string (a Spotify ID)`);
  }
  return encodeURIComponent(value.trim());
}

function checkRange(name, value, low, high) {
  if (!Number.isInteger(value) || value < low || value > high) {
    throw new RangeError(`${name} must be an integer from ${low} to ${high}, got ${JSON.stringify(value)}`);
  }
}

function checkChoice(name, value, choices) {
  if (!choices.includes(value)) {
    throw new RangeError(`${name} must be one of ${choices.join(", ")}; got ${JSON.stringify(value)}`);
  }
}

function chartParams({ period = "7d", sortBy = "streams", tier = "all", limit = 100 } = {}) {
  checkChoice("period", period, PERIODS);
  checkChoice("sortBy", sortBy, SORTS);
  checkChoice("tier", tier, TIERS);
  checkRange("limit", limit, 1, 500);
  return { period, sort_by: sortBy, tier, limit };
}

function headersToObject(headers) {
  const out = {};
  if (headers && typeof headers.forEach === "function") headers.forEach((v, k) => (out[k.toLowerCase()] = v));
  return out;
}

function intHeader(headers, name) {
  const value = headers[name.toLowerCase()];
  if (value == null || value === "") return null;
  const n = Number.parseInt(value, 10);
  return Number.isNaN(n) ? null : n;
}

function rateLimitInfo(headers) {
  const info = {
    limit: intHeader(headers, "X-RateLimit-Limit"),
    remaining: intHeader(headers, "X-RateLimit-Remaining"),
    reset: intHeader(headers, "X-RateLimit-Reset"),
  };
  return info.limit == null && info.remaining == null && info.reset == null ? null : info;
}

// The API sends two error shapes: {"error": {"code", "message"}, "request_id"}
// from the routes (404, 503, 500), and {"detail": ...} from the key check
// (401, 429) and from parameter validation (422).
function errorFor(status, text, headers) {
  let body = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = null;
  }
  let code = null;
  let requestId = null;
  let message = "";
  if (body && typeof body === "object") {
    if (body.error && typeof body.error === "object") {
      code = body.error.code ?? null;
      message = body.error.message || "";
    }
    if (!message && typeof body.detail === "string") message = body.detail;
    else if (!message && Array.isArray(body.detail)) {
      message = body.detail
        .map((d) => (d && typeof d === "object" ? `${(d.loc || []).join(".")}: ${d.msg}` : String(d)))
        .join("; ");
    }
    requestId = body.request_id ?? null;
  }
  if (!message) message = (text || "").slice(0, 200) || `HTTP ${status}`;

  const common = { status, code, requestId, body, headers };
  const suffix = requestId ? ` (request_id ${requestId})` : "";
  const label = `[${status}${code ? " " + code : ""}] `;

  if (status === 401) {
    return new AuthenticationError(`${label}${message} (check your key; get one at https://streamclout.io/api)`, common);
  }
  if (status === 404) return new NotFoundError(label + message + suffix, common);
  if (status === 429) {
    const b = body && typeof body === "object" ? body : {};
    const reset = intHeader(headers, "X-RateLimit-Reset") ?? b.reset ?? null;
    const retryAfter = intHeader(headers, "Retry-After") ?? b.retry_after ?? null;
    const limit = intHeader(headers, "X-RateLimit-Limit") ?? b.limit ?? null;
    let text429 = label + message;
    if (retryAfter != null) text429 += `; retry in ${retryAfter} s`;
    if (reset != null) text429 += ` (resets at Unix time ${reset})`;
    return new RateLimitError(text429, { ...common, limit, reset, retryAfter });
  }
  if (status === 400 || status === 422) return new BadRequestError(label + message + suffix, common);
  if (status >= 500) {
    return new ServerError(label + message + suffix, { ...common, retryAfter: intHeader(headers, "Retry-After") });
  }
  return new APIError(label + message + suffix, common);
}
