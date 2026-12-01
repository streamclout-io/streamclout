"""Response types for the streamclout.io public API (v1).

Every response is a plain dict. These TypedDicts describe the keys, so an
editor or type checker can help you. A value of None means the figure is not
known; it is not a measured zero. A total_streams of 0 also means no
published count, not zero plays.

Figures are daily snapshots, not real-time.
"""

from __future__ import annotations

from typing import List, Literal, Optional, TypedDict

Period = Literal["7d", "30d"]
SortBy = Literal["streams", "percent", "growth"]
Tier = Literal["all", "icon", "superstar", "mainstream", "rising", "emerging"]


class _ArtistBase(TypedDict):
    artist_id: str
    name: str


class Artist(_ArtistBase, total=False):
    """GET /api/v1/artists/{artist_id}"""

    avatar_url: Optional[str]
    monthly_listeners: Optional[int]
    followers: Optional[int]
    world_rank: Optional[int]  # Spotify's own world rank, given for its top 500 artists only
    total_streams: Optional[int]  # lifetime streams across the artist's releases
    total_tracks: Optional[int]
    total_albums: Optional[int]
    listeners_pct_change_7d: Optional[float]
    listeners_pct_change_30d: Optional[float]
    followers_pct_change_7d: Optional[float]
    followers_pct_change_30d: Optional[float]
    streams_pct_change_7d: Optional[float]
    streams_pct_change_30d: Optional[float]
    top_city_1: Optional[str]
    top_city_1_listeners: Optional[int]
    top_city_2: Optional[str]
    top_city_2_listeners: Optional[int]
    top_city_3: Optional[str]
    top_city_3_listeners: Optional[int]
    top_city_4: Optional[str]
    top_city_4_listeners: Optional[int]
    top_city_5: Optional[str]
    top_city_5_listeners: Optional[int]


class _DiscographyItemBase(TypedDict):
    album_id: str
    name: str


class DiscographyItem(_DiscographyItemBase, total=False):
    album_type: Optional[str]  # ALBUM, SINGLE or COMPILATION
    release_date: Optional[str]
    cover_art_url: Optional[str]
    total_tracks: Optional[int]
    total_streams: Optional[int]


class Discography(TypedDict):
    """GET /api/v1/artists/{artist_id}/discography"""

    artist_id: str
    albums: List[DiscographyItem]
    total: int


class _AlbumBase(TypedDict):
    album_id: str
    name: str


class Album(_AlbumBase, total=False):
    """GET /api/v1/albums/{album_id}. Flat: no track list."""

    album_type: Optional[str]
    artist_id: Optional[str]
    artist_name: Optional[str]
    release_date: Optional[str]
    cover_art_url: Optional[str]
    total_tracks: Optional[int]
    total_streams: Optional[int]
    streams_pct_change_7d: Optional[float]
    streams_pct_change_30d: Optional[float]
    streams_gained_7d: Optional[int]
    streams_gained_30d: Optional[int]
    days_since_release: Optional[int]


class _SearchTrackBase(TypedDict):
    track_id: str
    name: str


class SearchTrack(_SearchTrackBase, total=False):
    uri: str
    playcount: Optional[int]  # the track's Spotify play count
    duration_ms: Optional[int]
    explicit: Optional[bool]
    album_id: Optional[str]
    artist_id: Optional[str]


class SearchResult(TypedDict, total=False):
    """GET /api/v1/search. Artists, albums and tracks carry more keys than listed here."""

    artists: List[Artist]
    albums: List[Album]
    tracks: List[SearchTrack]
    total_artists: int
    total_albums: int
    total_tracks: int
    source: str
    track_album_name: Optional[dict]  # track uri -> album name
    track_artist_name: Optional[dict]  # track uri -> artist name
    track_cover_art: Optional[dict]  # track uri -> cover art URL


class ChartArtist(TypedDict, total=False):
    rank: int
    artist_id: str
    artist_name: str
    avatar_url: Optional[str]
    followers: Optional[int]
    monthly_listeners: Optional[int]
    world_rank: Optional[int]
    total_streams: Optional[int]
    total_tracks: Optional[int]
    total_albums: Optional[int]
    artist_tier: Optional[str]
    genres: Optional[List[str]]
    streams_gained: Optional[int]
    streams_pct_change: Optional[float]
    listeners_change_7d: Optional[int]
    listeners_pct_change_7d: Optional[float]
    top_city_1: Optional[str]
    stats_as_of: Optional[str]


class ChartAlbum(TypedDict, total=False):
    rank: int
    album_id: str
    album_name: str
    cover_art_url: Optional[str]
    artist_id: str
    artist_name: str
    artist_avatar_url: Optional[str]
    artist_tier: Optional[str]
    genres: Optional[List[str]]
    album_type: Optional[str]
    release_date: Optional[str]
    total_tracks: Optional[int]
    total_streams: Optional[int]
    streams_gained: Optional[int]
    streams_pct_change: Optional[float]
    days_since_release: Optional[int]


class ChartTrack(TypedDict, total=False):
    rank: int
    track_id: str
    track_name: str
    album_id: str
    album_name: str
    cover_art_url: Optional[str]
    artist_id: str
    artist_name: str
    artist_avatar_url: Optional[str]
    artist_tier: Optional[str]
    duration_ms: Optional[int]
    explicit: Optional[bool]
    total_streams: Optional[int]  # the track's lifetime play count
    streams_gained: Optional[int]
    streams_pct_change: Optional[float]
    days_since_release: Optional[int]


class _ChartMeta(TypedDict):
    period: str
    sort_by: str
    tier: str
    total: int


class ArtistChart(_ChartMeta):
    """GET /api/v1/charts/artists"""

    artists: List[ChartArtist]


class AlbumChart(_ChartMeta):
    """GET /api/v1/charts/albums"""

    albums: List[ChartAlbum]


class TrackChart(_ChartMeta):
    """GET /api/v1/charts/tracks"""

    tracks: List[ChartTrack]


class RateLimitStatus(TypedDict):
    """GET /api/v1/rate-limit. This call does not count against your quota."""

    tier: str
    limit: int
    used: int
    remaining: int
    reset: int  # Unix time when the next daily window starts (00:00 UTC)
