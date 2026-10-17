"""Links people paste into the search bar: Spotify, Apple Music, SoundCloud, Bandcamp, Discogs and Deezer
playlists, albums and tracks → a tracklist for `/get`.

None of these services offers a public, key-free tracklist API, so this reads the JSON each site embeds in
its public pages (the same data a browser renders). Pages change shape now and then; every parser is
best-effort and a failure means "couldn't read a tracklist from that link", never a crash.
"""
from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass
from urllib.parse import unquote, urlparse

import requests

from . import sources
from .sources import AlbumTrack, Release, _split_artist

BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0 Safari/537.36")

SERVICES = {   # host suffix → service name
    "open.spotify.com": "spotify", "spotify.link": "spotify", "music.apple.com": "apple music",
    "soundcloud.com": "soundcloud", "on.soundcloud.com": "soundcloud", "bandcamp.com": "bandcamp",
    "discogs.com": "discogs", "deezer.com": "deezer", "deezer.page.link": "deezer",
}


@dataclass
class Link:
    service: str
    kind: str          # playlist / album / track / release / unknown
    url: str


def recognize(text: str) -> Link | None:
    """Is this a link to a music service we can read? Doesn't touch the network."""
    text = text.strip()
    if not re.match(r"https?://", text, re.I):
        return None
    u = urlparse(text)
    host = u.netloc.lower().removeprefix("www.")
    service = next((s for suffix, s in SERVICES.items() if host == suffix or host.endswith("." + suffix)), None)
    if not service:
        return None
    path = u.path.lower()
    kind = "unknown"
    for k in ("playlist", "album", "track", "release", "master", "sets"):
        if f"/{k}/" in path or f"/{k}s/" in path:
            kind = {"sets": "playlist", "release": "album", "master": "album"}.get(k, k)
            break
    if service == "soundcloud" and kind == "unknown" and len([p for p in path.split("/") if p]) == 2:
        kind = "track"   # soundcloud.com/user/track-slug
    return Link(service, kind, text)


# ---------------------------------------------------------------- fetching (faked in tests)

def _fetch(url: str, headers: dict | None = None, **kw) -> requests.Response:
    r = sources._http.get(url, headers={"User-Agent": BROWSER_UA, **(headers or {})}, timeout=15, **kw)
    r.raise_for_status()
    return r


def _page(url: str) -> str:
    return _fetch(url).text


def _json(url: str, **kw) -> dict:
    return _fetch(url, **kw).json()


def _walk(node, want):
    """Every dict (depth-first) for which want(dict) is true."""
    if isinstance(node, dict):
        if want(node):
            yield node
        for v in node.values():
            yield from _walk(v, want)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, want)


def _script_json(page: str, marker: str) -> dict | list | None:
    """The JSON inside <script ... id="marker"> or type="marker" (the data a site's page renders from)."""
    m = re.search(rf'<script[^>]*(?:id|type)="{re.escape(marker)}"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        return None
    try:
        return json.loads(m[1].strip())
    except ValueError:
        return None


def _iso_seconds(d: str | int | float | None) -> int:
    """'PT6M51S' / 'PT1H2M3S' / milliseconds / seconds → seconds."""
    if d is None:
        return 0
    if isinstance(d, (int, float)):
        return round(d / 1000) if d > 10_000 else round(d)
    m = re.fullmatch(r"P(?:T)?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", d.strip())
    if m:
        return round(int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + float(m[3] or 0))
    m = re.fullmatch(r"(\d+):(\d{2})", d.strip())
    return int(m[1]) * 60 + int(m[2]) if m else 0


# ---------------------------------------------------------------- spotify

def spotify(url: str) -> Release | None:
    """The embed page carries the tracklist as JSON, no login needed."""
    m = re.search(r"open\.spotify\.com/(?:embed/)?(?:intl-[a-z]{2}/)?(playlist|album|track)/([A-Za-z0-9]+)", url)
    if not m:
        return None
    kind, sid = m[1], m[2]
    data = _script_json(_page(f"https://open.spotify.com/embed/{kind}/{sid}"), "__NEXT_DATA__")
    entity = next(_walk(data, lambda d: "trackList" in d or (kind == "track" and "title" in d and "duration" in d)), None)
    if not entity:
        return None
    name = entity.get("name") or entity.get("title") or kind
    items = entity.get("trackList") if kind != "track" else [entity]
    tracks = []
    for t in items or []:
        artist = t.get("subtitle") or (t.get("artists") and ", ".join(a.get("name", "") for a in t["artists"]))
        title = t.get("title") or t.get("name") or ""
        if title:
            tracks.append(AlbumTrack(title, _iso_seconds(t.get("duration")), None, (artist or "").strip() or None))
    if not tracks:
        return None
    artist = entity.get("subtitle") if kind != "playlist" else "various"
    rel = Release(artist or "various", name if kind != "track" else tracks[0].title, "Spotify", url, tracks)
    if kind == "album":   # album pages list the album artist once; track rows carry nothing
        rel.artist = tracks[0].artist or rel.artist
    return rel


# ---------------------------------------------------------------- apple music

_apple_token: str | None = None


def _apple_developer_token(page: str) -> str | None:
    """music.apple.com renders client-side; its web app carries a developer token for the catalog API."""
    global _apple_token
    if _apple_token:
        return _apple_token
    for src in re.findall(r'src="(/assets/index[^"]+\.js)"', page)[:2]:
        m = re.search(r'"(eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})"', _page("https://music.apple.com" + src))
        if m:
            _apple_token = m[1]
            return _apple_token
    return None


def apple(url: str) -> Release | None:
    m = re.search(r"music\.apple\.com/([a-z]{2})/(album|playlist|song)/[^/]*/([\w.-]+)", url)
    if not m:
        return None
    cc, kind, aid = m[1], m[2], m[3]
    token = _apple_developer_token(_page(url))
    if not token:
        return None
    hdr = {"Authorization": f"Bearer {token}", "Origin": "https://music.apple.com"}
    d = _json(f"https://amp-api.music.apple.com/v1/catalog/{cc}/{kind}s/{aid}", headers=hdr)
    item = (d.get("data") or [{}])[0]
    attrs = item.get("attributes") or {}
    rows = [item] if kind == "song" else ((item.get("relationships") or {}).get("tracks") or {}).get("data") or []
    tracks = [AlbumTrack(a["name"], _iso_seconds(a.get("durationInMillis")), None, a.get("artistName"))
              for r in rows if (a := r.get("attributes") or {}).get("name")]
    if not tracks:
        return None
    artist = "various" if kind == "playlist" else (attrs.get("artistName") or tracks[0].artist or "various")
    title = attrs.get("name") or (attrs.get("albumName") if kind == "song" else "") or tracks[0].title
    return Release(artist, title, "Apple Music", attrs.get("url") or url, tracks)


# ---------------------------------------------------------------- soundcloud

_sc_client_id: str | None = None


def _soundcloud_client_id(page: str) -> str | None:
    """SoundCloud's page hydration names its API client id; older pages had it inside a script bundle."""
    global _sc_client_id
    if _sc_client_id:
        return _sc_client_id
    if m := re.search(r'"hydratable":"apiClient","data":\{"id":"([A-Za-z0-9]{20,})"', page):
        _sc_client_id = m[1]
        return _sc_client_id
    for script in re.findall(r'<script[^>]+src="(https://a-v2\.sndcdn\.com/assets/[^"]+\.js)"', page)[::-1]:
        try:
            m = re.search(r'client_id\s*[:=]\s*"([A-Za-z0-9]{20,})"', _page(script))
        except requests.RequestException:
            continue
        if m:
            _sc_client_id = m[1]
            return _sc_client_id
    return None


def _sc_track(t: dict) -> AlbumTrack:
    user = (t.get("user") or {}).get("username") or (t.get("publisher_metadata") or {}).get("artist") or ""
    title, artist = _split_artist(t.get("title") or "", user)
    return AlbumTrack(title, _iso_seconds(t.get("duration") or t.get("full_duration")), None, artist or None)


def soundcloud(url: str) -> Release | None:
    """resolve → the set (first tracks in full, the rest as ids, fetched in batches) or the single track."""
    cid = _soundcloud_client_id(_page(url))
    if not cid:
        return None
    d = _json("https://api-v2.soundcloud.com/resolve", params={"url": url.split("?")[0], "client_id": cid})
    if d.get("kind") == "track":
        t = _sc_track(d)
        return Release(t.artist or "", t.title, "SoundCloud", url, [t])
    if d.get("kind") != "playlist":
        return None
    items = d.get("tracks") or []
    full = {t["id"]: t for t in items if "title" in t}
    missing = [str(t["id"]) for t in items if "title" not in t]
    for i in range(0, len(missing), 50):
        try:
            for t in _json("https://api-v2.soundcloud.com/tracks", params={"ids": ",".join(missing[i:i + 50]), "client_id": cid}):
                full[t["id"]] = t
        except (requests.RequestException, ValueError):
            break
    tracks = [_sc_track(full[t["id"]]) for t in items if t["id"] in full]
    if not tracks:
        return None
    owner = (d.get("user") or {}).get("username") or "various"
    return Release(owner if d.get("is_album") else "various", d.get("title") or "playlist", "SoundCloud", url, tracks)


# ---------------------------------------------------------------- discogs

def _discogs_name(a: dict) -> str:
    return re.sub(r"\s*\(\d+\)$", "", a.get("anv") or a.get("name") or "").strip()


def discogs(url: str) -> Release | None:
    """Discogs' API serves release data without a key (a User-Agent is enough)."""
    m = re.search(r"discogs\.com/(?:[a-z]{2}/)?(release|master)/(\d+)", url)
    if not m:
        return None
    kind, did = m[1], m[2]
    if kind == "master":
        did = _json(f"https://api.discogs.com/masters/{did}").get("main_release")
        if not did:
            return None
    r = _json(f"https://api.discogs.com/releases/{did}")
    artist = ", ".join(_discogs_name(a) for a in r.get("artists") or []) or "various"
    if artist.lower() == "various":
        artist = "various"
    tracks = []
    for t in r.get("tracklist") or []:
        if t.get("type_") not in (None, "track"):
            continue
        ta = ", ".join(_discogs_name(a) for a in t.get("artists") or []) or None
        tracks.append(AlbumTrack(t.get("title", ""), _iso_seconds(t.get("duration") or ""), None, ta))
    if not tracks:
        return None
    labels = r.get("labels") or []
    catno = (labels[0].get("catno") or "").strip() if labels else ""
    catalog = catno if catno and catno.lower() != "none" and re.search(r"\d", catno) else None
    return Release(artist, r.get("title", "release"), "Discogs", r.get("uri") or url, tracks, catalog)


# ---------------------------------------------------------------- deezer

def deezer(url: str) -> Release | None:
    m = re.search(r"deezer\.com/(?:[a-z]{2}/)?(album|playlist|track)/(\d+)", url)
    if not m:
        return None
    kind, did = m[1], m[2]
    if kind == "album":
        return sources.deezer_album(did)
    d = _json(f"https://api.deezer.com/{kind}/{did}")
    if "error" in d:
        return None
    if kind == "track":
        t = AlbumTrack(d["title"], d["duration"], d.get("preview"), d["artist"]["name"])
        return Release(t.artist, t.title, "Deezer", d.get("link") or url, [t])
    tracks = [AlbumTrack(t["title"], t["duration"], t.get("preview"), (t.get("artist") or {}).get("name"))
              for t in (d.get("tracks") or {}).get("data", [])]
    return Release("various", d.get("title") or "playlist", "Deezer", d.get("link") or url, tracks) if tracks else None


# ---------------------------------------------------------------- entry points

RESOLVERS = {"spotify": spotify, "apple music": apple, "soundcloud": soundcloud, "discogs": discogs,
             "deezer": deezer, "bandcamp": sources.bandcamp_release}

_cache: dict[str, tuple[float, Release | None]] = {}
_cache_lock = threading.Lock()
CACHE_TTL = 10 * 60


def resolve(url: str) -> Release | None:
    """A pasted link → its tracklist, or None if it isn't one we can read. Cached, so the suggestion that
    shows the link and the `get` that follows don't fetch the page twice."""
    link = recognize(url)
    if not link:
        return None
    key = url.strip()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL:
            return hit[1]
    try:
        rel = RESOLVERS[link.service](key)
    except (requests.RequestException, ValueError, KeyError, TypeError):
        rel = None
    with _cache_lock:
        _cache[key] = (time.time(), rel)
        if len(_cache) > 200:
            del _cache[next(iter(_cache))]
    return rel


def describe(url: str) -> dict | None:
    """What the search bar shows for a pasted link."""
    link = recognize(url)
    if not link:
        return None
    rel = resolve(url)
    out = {"service": link.service, "kind": link.kind, "url": url.strip()}
    if rel:
        out.update(kind=link.kind if link.kind != "unknown" else ("track" if len(rel.tracks) == 1 else "album"),
                   title=rel.title, artist=rel.artist, tracks=len(rel.tracks))
    return out
