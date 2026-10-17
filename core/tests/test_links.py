"""Pasted links → tracklists, with each site's page data faked."""
import json

import pytest

from tarab_core import links

SPOTIFY_EMBED = """<html><script id="__NEXT_DATA__" type="application/json">%s</script></html>""" % json.dumps({
    "props": {"pageProps": {"state": {"data": {"entity": {
        "type": "playlist", "name": "sunday warmup", "subtitle": "jon",
        "trackList": [
            {"title": "Can You Feel It", "subtitle": "Mr. Fingers", "duration": 321000},
            {"title": "LesAlpx", "subtitle": "Floating Points", "duration": 400000},
        ]}}}}}})

APPLE_PAGE = '<html><script type="module" src="/assets/index~abc.js"></script></html>'
APPLE_BUNDLE = 'x="eyJ0eXAiOiJKV1QiLCJhbGciOiJFUzI1NiJ9.eyJpc3MiOiJBTVBXZWJQbGF5In0.c2lnbmF0dXJlc2lnbmF0dXJl"'
APPLE_ALBUM = {"data": [{"attributes": {"name": "Knock Knock", "artistName": "DJ Koze", "url": "https://music.apple.com/us/album/knock-knock/1346380512"},
                         "relationships": {"tracks": {"data": [
                             {"attributes": {"name": "Pick Up", "artistName": "DJ Koze", "durationInMillis": 300000}},
                             {"attributes": {"name": "Baby (feat. Kurt Wagner)", "artistName": "DJ Koze", "durationInMillis": 273000}}]}}}]}
APPLE_PLAYLIST = {"data": [{"attributes": {"name": "for mom's kitchen"}, "relationships": {"tracks": {"data": [
    {"attributes": {"name": "Rain", "artistName": "Kerri Chandler", "durationInMillis": 444000}},
    {"attributes": {"name": "Baby", "artistName": "Four Tet", "durationInMillis": 273000}}]}}}]}

SC_PAGE = """<html><script>window.__sc_hydration = [{"hydratable":"apiClient","data":{"id":"AbCdEfGhIjKlMnOpQrStUvWxYz123456","isExpiring":true}}];</script></html>"""
SC_SET = {"kind": "playlist", "title": "basement 130+", "is_album": False, "user": {"username": "sam"},
          "tracks": [{"id": 1, "title": "Shades of Jae", "duration": 370000, "user": {"username": "Moodymann"}}, {"id": 2}]}
SC_TRACKS = [{"id": 2, "title": "Repair - Page-R", "duration": 411000, "user": {"username": "SUS"}}]

DISCOGS_RELEASE = {"title": "Silentintroduction", "uri": "https://www.discogs.com/release/1-x", "year": 1997,
                   "artists": [{"name": "Moodymann (2)"}], "labels": [{"catno": "PPLP 001"}],
                   "tracklist": [{"position": "A1", "type_": "track", "title": "Shades Of Jae", "duration": "6:10"},
                                 {"position": "", "type_": "heading", "title": "Side B"},
                                 {"position": "B1", "type_": "track", "title": "Sunday Morning", "duration": "6:30"}]}


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    @property
    def text(self):
        return self.body if isinstance(self.body, str) else json.dumps(self.body)

    def json(self):
        return self.body if not isinstance(self.body, str) else json.loads(self.body)


@pytest.fixture
def pages(monkeypatch):
    served: dict[str, object] = {}
    calls = []

    def fetch(url, **kw):
        calls.append(url)
        for prefix, body in served.items():
            if url.startswith(prefix):
                return FakeResponse(body)
        raise AssertionError(f"unexpected fetch {url}")

    monkeypatch.setattr(links, "_fetch", fetch)
    monkeypatch.setattr(links, "_cache", {})
    monkeypatch.setattr(links, "_sc_client_id", None)
    monkeypatch.setattr(links, "_apple_token", None)
    served["calls"] = calls
    return served


def test_recognize():
    assert links.recognize("https://open.spotify.com/playlist/37i9dQZF1DX4dyzvuaRJ0n?si=x").kind == "playlist"
    assert links.recognize("https://music.apple.com/us/album/knock-knock/1346380512").service == "apple music"
    assert links.recognize("https://soundcloud.com/sam/sets/basement").kind == "playlist"
    assert links.recognize("https://soundcloud.com/sam/one-track").kind == "track"
    assert links.recognize("https://www.discogs.com/release/12345-Moodymann-Silentintroduction").kind == "album"
    assert links.recognize("https://label.bandcamp.com/album/some-ep").service == "bandcamp"
    assert links.recognize("Moodymann - Shades of Jae") is None
    assert links.recognize("https://example.com/album/x") is None


def test_spotify_playlist(pages):
    pages["https://open.spotify.com/embed/playlist/abc"] = SPOTIFY_EMBED
    rel = links.resolve("https://open.spotify.com/playlist/abc?si=1")
    assert rel.title == "sunday warmup" and rel.artist == "various"
    qs = rel.queries(with_audio=False)
    assert [str(q) for q in qs] == ["Mr. Fingers - Can You Feel It", "Floating Points - LesAlpx"]
    assert qs[0].length == 321


def test_apple_album_and_playlist(pages):
    pages["https://music.apple.com/us/"] = APPLE_PAGE
    pages["https://music.apple.com/assets/index~abc.js"] = APPLE_BUNDLE
    pages["https://amp-api.music.apple.com/v1/catalog/us/albums/1346380512"] = APPLE_ALBUM
    pages["https://amp-api.music.apple.com/v1/catalog/us/playlists/pl.u-1"] = APPLE_PLAYLIST
    album = links.resolve("https://music.apple.com/us/album/knock-knock/1346380512")
    assert (album.artist, album.title, [t.length for t in album.tracks]) == ("DJ Koze", "Knock Knock", [300, 273])
    pl = links.resolve("https://music.apple.com/us/playlist/for-moms-kitchen/pl.u-1")
    assert [str(q) for q in pl.queries(with_audio=False)] == ["Kerri Chandler - Rain", "Four Tet - Baby"]
    assert pages["calls"].count("https://music.apple.com/assets/index~abc.js") == 1   # token is kept


def test_soundcloud_set_fetches_stub_tracks(pages):
    pages["https://soundcloud.com/sam/sets/basement"] = SC_PAGE
    pages["https://api-v2.soundcloud.com/resolve"] = SC_SET
    pages["https://api-v2.soundcloud.com/tracks"] = SC_TRACKS
    rel = links.resolve("https://soundcloud.com/sam/sets/basement")
    assert [str(q) for q in rel.queries(with_audio=False)] == ["Moodymann - Shades of Jae", "Repair - Page-R"]
    assert rel.tracks[1].artist == "Repair"   # "Artist - Title" titles are split


def test_discogs_release_skips_headings_and_keeps_catalog(pages):
    pages["https://api.discogs.com/releases/12345"] = DISCOGS_RELEASE
    rel = links.resolve("https://www.discogs.com/release/12345-Moodymann-Silentintroduction")
    assert rel.artist == "Moodymann" and rel.catalog == "PPLP 001"
    assert [(t.title, t.length) for t in rel.tracks] == [("Shades Of Jae", 370), ("Sunday Morning", 390)]


def test_resolve_is_cached_and_unreadable_links_are_none(pages):
    pages["https://api.discogs.com/releases/12345"] = DISCOGS_RELEASE
    url = "https://www.discogs.com/release/12345-x"
    links.resolve(url)
    links.resolve(url)
    assert pages["calls"].count("https://api.discogs.com/releases/12345") == 1
    pages["https://open.spotify.com/embed/album/zzz"] = "<html>nothing here</html>"
    assert links.resolve("https://open.spotify.com/album/zzz") is None
    d = links.describe("https://open.spotify.com/album/zzz")
    assert d == {"service": "spotify", "kind": "album", "url": "https://open.spotify.com/album/zzz"}
    d = links.describe(url)
    assert d["tracks"] == 2 and d["title"] == "Silentintroduction"
