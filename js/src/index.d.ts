// Types for the streamclout.io public API (v1) client.
//
// A value of null means the figure is not known; it is not a measured zero.
// A total_streams of 0 also means no published count, not zero plays.
// Figures are daily snapshots, not real-time.

export declare const VERSION: string;
export declare const DEFAULT_BASE_URL: string;
export declare const RAPIDAPI_HOST: string;
export declare const RAPIDAPI_BASE_URL: string;
export declare const ENV_VAR: "STREAMCLOUT_API_KEY";
export declare const RAPIDAPI_ENV_VAR: "STREAMCLOUT_RAPIDAPI_KEY";

export type Period = "7d" | "30d";
export type SortBy = "streams" | "percent" | "growth";
export type Tier = "all" | "icon" | "superstar" | "mainstream" | "rising" | "emerging";

export interface ClientOptions {
  /** Your streamclout.io API key ("sc_..."). Defaults to process.env.STREAMCLOUT_API_KEY. */
  apiKey?: string;
  /** A RapidAPI key, for paid plans bought on RapidAPI. Defaults to process.env.STREAMCLOUT_RAPIDAPI_KEY. */
  rapidApiKey?: string;
  /** The API's address. Change it only for testing. */
  baseUrl?: string;
  /** Milliseconds to wait for each request. Default 30000. */
  timeoutMs?: number;
  /** A fetch to use instead of globalThis.fetch. */
  fetch?: typeof globalThis.fetch;
}

export interface ChartOptions {
  period?: Period;
  sortBy?: SortBy;
  tier?: Tier;
  /** 1 to 500. Default 100. */
  limit?: number;
}

export interface RateLimitInfo {
  limit: number | null;
  remaining: number | null;
  /** Unix time when the next daily window starts. */
  reset: number | null;
}

/** GET /api/v1/artists/{artist_id} */
export interface Artist {
  artist_id: string;
  name: string;
  avatar_url?: string | null;
  monthly_listeners?: number | null;
  followers?: number | null;
  /** Spotify's own world rank, given for its top 500 artists only. */
  world_rank?: number | null;
  /** Lifetime streams across the artist's releases. */
  total_streams?: number | null;
  total_tracks?: number | null;
  total_albums?: number | null;
  listeners_pct_change_7d?: number | null;
  listeners_pct_change_30d?: number | null;
  followers_pct_change_7d?: number | null;
  followers_pct_change_30d?: number | null;
  streams_pct_change_7d?: number | null;
  streams_pct_change_30d?: number | null;
  top_city_1?: string | null;
  top_city_1_listeners?: number | null;
  top_city_2?: string | null;
  top_city_2_listeners?: number | null;
  top_city_3?: string | null;
  top_city_3_listeners?: number | null;
  top_city_4?: string | null;
  top_city_4_listeners?: number | null;
  top_city_5?: string | null;
  top_city_5_listeners?: number | null;
}

export interface DiscographyItem {
  album_id: string;
  name: string;
  /** ALBUM, SINGLE or COMPILATION */
  album_type?: string | null;
  release_date?: string | null;
  cover_art_url?: string | null;
  total_tracks?: number | null;
  total_streams?: number | null;
}

/** GET /api/v1/artists/{artist_id}/discography */
export interface Discography {
  artist_id: string;
  albums: DiscographyItem[];
  total: number;
}

/** GET /api/v1/albums/{album_id}. Flat: no track list. */
export interface Album {
  album_id: string;
  name: string;
  album_type?: string | null;
  artist_id?: string | null;
  artist_name?: string | null;
  release_date?: string | null;
  cover_art_url?: string | null;
  total_tracks?: number | null;
  total_streams?: number | null;
  streams_pct_change_7d?: number | null;
  streams_pct_change_30d?: number | null;
  streams_gained_7d?: number | null;
  streams_gained_30d?: number | null;
  days_since_release?: number | null;
}

export interface SearchTrack {
  track_id: string;
  name: string;
  uri?: string;
  /** The track's Spotify play count. */
  playcount?: number | null;
  duration_ms?: number | null;
  explicit?: boolean | null;
  album_id?: string | null;
  artist_id?: string | null;
  [key: string]: unknown;
}

/** GET /api/v1/search. Artists, albums and tracks carry more keys than listed here. */
export interface SearchResult {
  artists: Array<Artist & Record<string, unknown>>;
  albums: Array<Album & Record<string, unknown>>;
  tracks: SearchTrack[];
  total_artists: number;
  total_albums: number;
  total_tracks: number;
  source: string;
  /** track uri to album name */
  track_album_name?: Record<string, string> | null;
  /** track uri to artist name */
  track_artist_name?: Record<string, string> | null;
  /** track uri to cover art URL */
  track_cover_art?: Record<string, string> | null;
}

export interface ChartArtist {
  rank: number;
  artist_id: string;
  artist_name: string;
  avatar_url?: string | null;
  followers?: number | null;
  monthly_listeners?: number | null;
  world_rank?: number | null;
  total_streams?: number | null;
  total_tracks?: number | null;
  total_albums?: number | null;
  artist_tier?: string | null;
  genres?: string[] | null;
  streams_gained?: number | null;
  streams_pct_change?: number | null;
  listeners_change_7d?: number | null;
  listeners_pct_change_7d?: number | null;
  top_city_1?: string | null;
  stats_as_of?: string | null;
}

export interface ChartAlbum {
  rank: number;
  album_id: string;
  album_name: string;
  cover_art_url?: string | null;
  artist_id: string;
  artist_name: string;
  artist_avatar_url?: string | null;
  artist_tier?: string | null;
  genres?: string[] | null;
  album_type?: string | null;
  release_date?: string | null;
  total_tracks?: number | null;
  total_streams?: number | null;
  streams_gained?: number | null;
  streams_pct_change?: number | null;
  days_since_release?: number | null;
}

export interface ChartTrack {
  rank: number;
  track_id: string;
  track_name: string;
  album_id: string;
  album_name: string;
  cover_art_url?: string | null;
  artist_id: string;
  artist_name: string;
  artist_avatar_url?: string | null;
  artist_tier?: string | null;
  duration_ms?: number | null;
  explicit?: boolean | null;
  /** The track's lifetime play count. */
  total_streams?: number | null;
  streams_gained?: number | null;
  streams_pct_change?: number | null;
  days_since_release?: number | null;
}

interface ChartMeta {
  period: string;
  sort_by: string;
  tier: string;
  total: number;
}

export interface ArtistChart extends ChartMeta { artists: ChartArtist[] }
export interface AlbumChart extends ChartMeta { albums: ChartAlbum[] }
export interface TrackChart extends ChartMeta { tracks: ChartTrack[] }

/** GET /api/v1/rate-limit. Does not count against your quota. */
export interface RateLimitStatus {
  tier: string;
  limit: number;
  used: number;
  remaining: number;
  /** Unix time when the next daily window starts (00:00 UTC). */
  reset: number;
}

export declare class Client {
  constructor(options?: ClientOptions);
  readonly baseUrl: string;
  timeoutMs: number;
  /** The X-RateLimit-* headers of the last answer, or null. */
  lastRateLimit: RateLimitInfo | null;
  getArtist(artistId: string): Promise<Artist>;
  getDiscography(artistId: string): Promise<Discography>;
  getAlbum(albumId: string): Promise<Album>;
  search(q: string, options?: { limit?: number }): Promise<SearchResult>;
  topArtists(options?: ChartOptions): Promise<ArtistChart>;
  topAlbums(options?: ChartOptions): Promise<AlbumChart>;
  topTracks(options?: ChartOptions): Promise<TrackChart>;
  rateLimit(): Promise<RateLimitStatus>;
}

export declare class StreamcloutError extends Error {}
export declare class MissingAPIKeyError extends StreamcloutError {}
export declare class APIConnectionError extends StreamcloutError {
  cause?: unknown;
}
export declare class APIError extends StreamcloutError {
  status: number;
  code: string | null;
  requestId: string | null;
  body: unknown;
  headers: Record<string, string>;
}
export declare class BadRequestError extends APIError {}
export declare class AuthenticationError extends APIError {}
export declare class NotFoundError extends APIError {}
export declare class RateLimitError extends APIError {
  limit: number | null;
  reset: number | null;
  retryAfter: number | null;
}
export declare class ServerError extends APIError {
  retryAfter: number | null;
}
