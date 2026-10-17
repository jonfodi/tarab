"""Search suggestions for the home search bar: artists, releases and tracks for partial text.

Deezer answers in ~100ms and covers most released music; Bandcamp adds underground releases. Each query
runs the lookups in parallel with a short budget, so a slow service costs nothing but its own rows. Results
are cached; the client debounces and cancels, the server just answers fast.
"""
from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

import requests

from . import sources
from .text import Query, fmt_len, norm

BUDGET = 3.0          # s per lookup
LIMIT = 5             # rows per group
_cache: dict[str, tuple[float, dict]] = {}
_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="suggest")
CACHE_TTL = 5 * 60


def _deezer(path: str, **params) -> list[dict]:
    try:
        r = sources._http.get(f"https://api.deezer.com/{path}", params=params, timeout=BUDGET)
        return r.json().get("data", []) if r.ok else []
    except (requests.RequestException, ValueError):
        return []


def _artists(q: str) -> list[dict]:
    return [{"id": a["id"], "name": a["name"], "picture": a.get("picture_medium") or a.get("picture"),
             "url": a.get("link")} for a in _deezer("search/artist", q=q, limit=LIMIT)]


def _release_row(a: dict, year: str | None = None) -> dict:
    return {"id": a["id"], "artist": a["artist"]["name"], "title": a["title"], "year": year,
            "cover": a.get("cover_medium") or a.get("cover"), "url": a.get("link"), "source": "Deezer"}


def _releases(q: str) -> list[dict]:
    albums = _deezer("search/album", q=q, limit=LIMIT)
    # The search rows carry no date; one small request per album, in parallel, gets the year.
    years = list(_pool.map(lambda a: _year(a["id"]), albums)) if albums else []
    return [_release_row(a, y) for a, y in zip(albums, years)]


def _year(album_id: int) -> str | None:
    try:
        d = sources._http.get(f"https://api.deezer.com/album/{album_id}", timeout=BUDGET).json()
        return (d.get("release_date") or "")[:4] or None
    except (requests.RequestException, ValueError):
        return None


def _bandcamp_releases(q: str) -> list[dict]:
    out = []
    for hit in sources._bandcamp_search(q, "a")[:LIMIT]:
        if hit.get("type") != "a":
            continue
        title, artist = sources._split_artist(hit.get("name", ""), hit.get("band_name", ""))
        out.append({"id": hit.get("id"), "artist": artist, "title": title, "year": None, "cover": hit.get("img"),
                    "url": hit.get("item_url_path"), "source": "Bandcamp"})
    return out


def _tracks(q: str, in_library: Callable[[str], bool]) -> list[dict]:
    out = []
    for t in _deezer("search/track", q=q, limit=LIMIT):
        artist, title = t["artist"]["name"], t["title"]
        key = Query(artist, title).key
        out.append({"id": t["id"], "artist": artist, "title": title, "release": (t.get("album") or {}).get("title"),
                    "length": t.get("duration"), "in_library": in_library(key),
                    "query": f"{artist} - {title}" + (f" | {fmt_len(t['duration'])}" if t.get("duration") else "")})
    return out


def _merge_releases(deezer: list[dict], bandcamp: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in deezer + bandcamp:
        k = (norm(r["artist"]), norm(r["title"]))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out[:LIMIT + 2]


def suggest(text: str, in_library: Callable[[str], bool] = lambda key: False) -> dict:
    """{"artists": [...], "releases": [...], "tracks": [...]} for partial text."""
    q = " ".join(text.split())
    if len(q) < 2:
        return {"artists": [], "releases": [], "tracks": []}
    with _lock:
        hit = _cache.get(q.lower())
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
    fa = _pool.submit(_artists, q)
    fr = _pool.submit(_releases, q)
    fb = _pool.submit(_bandcamp_releases, q)
    ft = _pool.submit(_tracks, q, in_library)
    result = {"artists": _result(fa), "releases": _merge_releases(_result(fr), _result(fb)), "tracks": _result(ft)}
    with _lock:
        _cache[q.lower()] = (time.time(), result)
        if len(_cache) > 300:
            del _cache[next(iter(_cache))]
    return result


def _result(future, default=None):
    try:
        return future.result(timeout=BUDGET + 1)
    except Exception:
        return default if default is not None else []


def artist_releases(artist_id: int | str) -> dict:
    """`open →` on an artist: their releases, newest first."""
    rows = _deezer(f"artist/{artist_id}/albums", limit=50)
    rows.sort(key=lambda a: a.get("release_date") or "", reverse=True)
    name = ""
    try:
        name = sources._http.get(f"https://api.deezer.com/artist/{artist_id}", timeout=BUDGET).json().get("name", "")
    except (requests.RequestException, ValueError):
        pass
    return {"artists": [], "tracks": [],
            "releases": [_release_row({**a, "artist": {"name": name}}, (a.get("release_date") or "")[:4] or None)
                         for a in rows]}
