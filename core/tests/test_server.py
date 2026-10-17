"""The local API: auth, job queue, events stream, wishlist."""
import json
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from tarab_core import server
from tarab_core.fetcher import Result, Status


class FakeFetcher:
    def __init__(self, sink):
        self.sink = sink

    def fetch(self, q, opts):
        from tarab_core.events import Event
        self.sink(Event("start", str(q), str(q)))
        if "Rare" in q.title:
            return Result(str(q), Status.NOT_FOUND, note="no matching files")
        return Result(str(q), Status.OK, f"/HQ/{q}.flac", "lossless", "ok")


@pytest.fixture
def api(monkeypatch):
    app = server.App()
    app.fetcher = lambda sink: FakeFetcher(sink)
    app.ready = lambda: True
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(app))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"

    def call(method, path, body=None, token=app.token):
        req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body else None,
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    yield call, app, base
    httpd.shutdown()


def test_requires_token(api):
    call, _, _ = api
    assert call("GET", "/status", token="nope")[0] == 401
    status, body = call("GET", "/status")
    assert status == 200 and body["setup_done"] is False


def test_settings_hide_api_key(api):
    call, app, _ = api
    app.settings.slskd_api_key = "secret"
    assert "slskd_api_key" not in call("GET", "/settings")[1]
    assert call("PUT", "/settings", {"make_lq": True, "slskd_api_key": "x"})[1]["make_lq"] is True
    assert app.settings.slskd_api_key == "secret"


def test_get_queues_jobs_and_rare_ones_go_to_wishlist(api):
    call, app, _ = api
    status, body = call("POST", "/get", {"text": "TITLE - ARTIST\nElvism - Burger/Ink\nRare One - Repair | 6:51"})
    assert status == 200 and [j["query"] for j in body["jobs"]] == ["Burger/Ink - Elvism", "Repair - Rare One"]
    for _ in range(50):
        jobs = call("GET", "/jobs")[1]["jobs"]
        if all(j["status"] not in ("queued", "running") for j in jobs):
            break
        time.sleep(0.05)
    assert [j["status"] for j in jobs] == ["ok", "not_found"]
    assert [w["line"] for w in call("GET", "/wishlist")[1]["wishes"]] == ["Repair - Rare One | 6:51"]


def test_bad_input(api):
    call, _, _ = api
    assert call("POST", "/get", {"text": "no dash here"})[0] == 400
    assert call("GET", "/nope")[0] == 404


def test_events_stream(api):
    call, _, base = api
    got = []

    def listen():
        with urllib.request.urlopen(f"{base}/events?token={api[1].token}", timeout=5) as r:
            for line in r:
                if line.startswith(b"data:"):
                    got.append(json.loads(line[5:]))
                    if any(m.get("kind") == "event" for m in got):
                        return

    t = threading.Thread(target=listen, daemon=True)
    t.start()
    time.sleep(0.3)
    call("POST", "/get", {"text": "Leod - Untitled 09"})
    t.join(5)
    assert any(m["kind"] == "event" and m["event"]["kind"] == "start" for m in got)


def test_get_params_suggest_and_links(api, monkeypatch):
    call, app, _ = api
    from tarab_core import links, suggest
    monkeypatch.setattr(suggest, "suggest", lambda q, in_library: {"artists": [], "releases": [],
                                                                    "tracks": [{"query": q}]})
    assert call("GET", "/suggest?q=moody")[1]["tracks"] == [{"query": "moody"}]
    monkeypatch.setattr(links, "describe", lambda u: {"service": "spotify", "kind": "playlist", "url": u, "tracks": 2})
    body = call("GET", "/suggest?q=https%3A%2F%2Fopen.spotify.com%2Fplaylist%2Fabc")[1]
    assert body["link"]["service"] == "spotify" and body["tracks"] == []
    from tarab_core.sources import AlbumTrack, Release
    rel = Release("various", "pl", "Spotify", "https://open.spotify.com/playlist/abc",
                  [AlbumTrack("Can You Feel It", 321, None, "Mr. Fingers")])
    monkeypatch.setattr(links, "resolve", lambda u: rel)
    status, body = call("POST", "/get", {"url": "https://open.spotify.com/playlist/abc"})
    assert status == 200 and body["jobs"][0]["query"] == "Mr. Fingers - Can You Feel It"
    monkeypatch.setattr(links, "resolve", lambda u: None)
    assert call("POST", "/get", {"url": "https://open.spotify.com/playlist/zzz"})[0] == 422


def test_playlists_routes(api, tmp_path):
    call, app, _ = api
    app.settings.playlists_dir = str(tmp_path / "pl")
    app.settings.hq_dir = str(tmp_path / "HQ")
    (tmp_path / "HQ").mkdir()
    f = tmp_path / "HQ" / "Moodymann - Shades of Jae.flac"
    f.write_bytes(b"x" * 100)
    app.state.put_track("moodymann|shadesofjae", "Moodymann", "Shades of Jae", f, 3, "ok", "", 370.0, "peer",
                        meta={"bpm": 121, "key": "5A", "release": "Silentintroduction"})
    assert call("GET", "/playlists")[1]["playlists"] == []
    status, d = call("POST", "/playlists", {"name": "sunday warmup"})
    assert status == 200 and d["synced"] is None
    assert call("POST", "/playlists", {"name": "sunday warmup"})[0] == 409
    assert call("POST", "/playlists", {"name": ""})[0] == 400
    d = call("POST", "/playlists/add", {"name": "sunday warmup", "keys": ["moodymann|shadesofjae", "nope"]})[1]
    assert d["count"] == 1
    tracks = call("GET", "/playlists/tracks?name=sunday%20warmup")[1]["tracks"]
    assert tracks[0]["bpm"] == 121 and tracks[0]["musical_key"] == "5A"
    lib = call("GET", "/library")[1]["tracks"][0]
    assert (lib["bpm"], lib["musical_key"], lib["release"]) == (121, "5A", "Silentintroduction")
    assert call("POST", "/playlists/rename", {"name": "sunday warmup", "new_name": "sunday"})[1]["name"] == "sunday"
    assert call("POST", "/playlists/sync", {"name": "sunday"})[0] == 404   # no USB set
