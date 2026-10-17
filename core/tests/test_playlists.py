"""Playlists as folders: create, rename, add copies, sync status against a USB folder."""
from pathlib import Path

import pytest

from tarab_core.playlists import Playlists


@pytest.fixture
def lib(tmp_path):
    hq = tmp_path / "HQ"
    hq.mkdir()
    files = []
    for name in ("Moodymann - Shades of Jae.flac", "DJ Koze - Pick Up.flac", "Four Tet - Baby.aiff"):
        p = hq / name
        p.write_bytes(name.encode() * 10)
        files.append(p)
    return files


def test_create_add_and_originals_stay(tmp_path, lib):
    pl = Playlists(tmp_path / "playlists")
    assert pl.list() == []
    d = pl.create("sunday warmup")
    assert d["name"] == "sunday warmup" and d["synced"] is None   # no USB set
    pl.add("sunday warmup", lib[:2])
    assert pl.tracks("sunday warmup") == ["DJ Koze - Pick Up.flac", "Moodymann - Shades of Jae.flac"]
    assert all(p.exists() for p in lib)
    pl.add("sunday warmup", lib[:1])   # again: no duplicates, no error
    assert len(pl.tracks("sunday warmup")) == 2
    with pytest.raises(FileExistsError):
        pl.create("sunday warmup")
    with pytest.raises(ValueError):
        pl.create("  ")


def test_names_are_safe_folder_names(tmp_path):
    pl = Playlists(tmp_path / "playlists")
    assert pl.create("basement: 130/140")["name"] == "basement- 130-140"


def test_rename_and_remove(tmp_path, lib):
    pl = Playlists(tmp_path / "playlists")
    pl.create("friday")
    pl.add("friday", lib)
    assert pl.rename("friday", "friday late")["name"] == "friday late"
    assert not (tmp_path / "playlists" / "friday").exists()
    pl.remove("friday late", ["Four Tet - Baby.aiff", "not there.flac"])
    assert len(pl.tracks("friday late")) == 2 and lib[2].exists()
    with pytest.raises(FileNotFoundError):
        pl.add("nope", lib)


def test_sync_status_against_usb(tmp_path, lib):
    usb = tmp_path / "USB"
    pl = Playlists(tmp_path / "playlists", usb)
    pl.create("basement")
    assert pl.synced("basement") is None            # USB not plugged in
    usb.mkdir()
    assert pl.synced("basement") is True            # both empty
    pl.add("basement", lib[:2])
    assert pl.synced("basement") is False
    pl.sync("basement")
    assert pl.synced("basement") is True
    assert sorted(p.name for p in (usb / "basement").iterdir()) == pl.tracks("basement")
    pl.remove("basement", [lib[0].name])
    assert pl.synced("basement") is False
    pl.sync("basement")                             # extras on the USB are removed
    assert [p.name for p in (usb / "basement").iterdir()] == ["DJ Koze - Pick Up.flac"]
    assert pl.rename("basement", "basement 130+")["synced"] is True


def test_list_is_newest_first(tmp_path):
    pl = Playlists(tmp_path / "playlists")
    import os, time
    pl.create("old")
    os.utime(pl.folder("old"), (time.time() - 100, time.time() - 100))
    pl.create("new")
    names = [d["name"] for d in pl.list()]
    assert names[0] == "new" or names == ["new", "old"]
