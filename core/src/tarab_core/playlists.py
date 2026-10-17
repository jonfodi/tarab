"""Playlists are folders on disk: one folder per playlist under the playlists dir, holding copies of library
tracks (never the originals), so a playlist can be copied to a USB stick as-is for a set.

Sync status compares a playlist folder with the same-named folder on the USB: synced when both hold the same
files (names and sizes). Adding or removing a track makes it not synced; `sync` copies the folder over.
"""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

from .audio import AUDIO_EXT

META = ".tarab.json"   # reserved for later (owner, cover); folders without it are still playlists


def _safe_name(name: str) -> str:
    name = re.sub(r"[/:\\]", "-", name).strip(" .")
    if not name or name.startswith("."):
        raise ValueError("a playlist needs a name")
    return name


def _audio_files(folder: Path) -> dict[str, int]:
    """{filename: size} for the audio files in a folder."""
    if not folder.is_dir():
        return {}
    return {p.name: p.stat().st_size for p in folder.iterdir()
            if p.is_file() and p.suffix.lower().lstrip(".") in AUDIO_EXT}


class Playlists:
    def __init__(self, root: Path, usb: Path | None = None):
        self.root, self.usb = root, usb

    def folder(self, name: str) -> Path:
        return self.root / _safe_name(name)

    def _usb_folder(self, name: str) -> Path | None:
        return self.usb / _safe_name(name) if self.usb else None

    def synced(self, name: str) -> bool | None:
        """True / False, or None when no USB is set or it isn't plugged in."""
        if not self.usb or not self.usb.exists():
            return None
        return _audio_files(self.folder(name)) == _audio_files(self._usb_folder(name))

    def describe(self, folder: Path) -> dict:
        files = _audio_files(folder)
        st = folder.stat()
        return {"name": folder.name, "path": str(folder), "synced": self.synced(folder.name),
                "created_at": st.st_birthtime if hasattr(st, "st_birthtime") else st.st_mtime,
                "updated_at": st.st_mtime, "count": len(files)}

    def list(self) -> list[dict]:
        """Every playlist, newest first."""
        if not self.root.is_dir():
            return []
        folders = [p for p in self.root.iterdir() if p.is_dir() and not p.name.startswith(".")]
        return sorted((self.describe(p) for p in folders), key=lambda d: d["created_at"], reverse=True)

    def create(self, name: str) -> dict:
        folder = self.folder(name)
        if folder.exists():
            raise FileExistsError(f"a playlist called {folder.name} already exists")
        folder.mkdir(parents=True)
        return self.describe(folder)

    def rename(self, name: str, new_name: str) -> dict:
        src, dest = self.folder(name), self.folder(new_name)
        if not src.is_dir():
            raise FileNotFoundError(f"no playlist called {name}")
        if dest.exists() and dest != src:
            raise FileExistsError(f"a playlist called {dest.name} already exists")
        src.rename(dest)
        if (u := self._usb_folder(name)) and u.is_dir() and not (self.usb / dest.name).exists():
            u.rename(self.usb / dest.name)   # keep the USB copy in step, so sync status survives a rename
        return self.describe(dest)

    def add(self, name: str, paths: list[Path]) -> dict:
        """Copy library files into the playlist (originals are never moved)."""
        folder = self.folder(name)
        if not folder.is_dir():
            raise FileNotFoundError(f"no playlist called {name}")
        for p in paths:
            if p.is_file() and not (folder / p.name).exists():
                shutil.copy2(p, folder / p.name)
        folder.touch()
        return self.describe(folder)

    def remove(self, name: str, filenames: list[str]) -> dict:
        """Take copies out of the playlist. Library originals are untouched."""
        folder = self.folder(name)
        if not folder.is_dir():
            raise FileNotFoundError(f"no playlist called {name}")
        for fn in filenames:
            target = folder / Path(fn).name
            if target.is_file():
                target.unlink()
        folder.touch()
        return self.describe(folder)

    def tracks(self, name: str) -> list[str]:
        """Filenames in the playlist, in name order (the order a CDJ shows)."""
        return sorted(_audio_files(self.folder(name)))

    def sync(self, name: str) -> dict:
        """Make the USB folder match the local one: copy missing/changed files, delete extras."""
        if not self.usb:
            raise FileNotFoundError("no USB folder set")
        if not self.usb.exists():
            raise FileNotFoundError(f"{self.usb} isn't plugged in")
        src, dest = self.folder(name), self._usb_folder(name)
        if not src.is_dir():
            raise FileNotFoundError(f"no playlist called {name}")
        dest.mkdir(parents=True, exist_ok=True)
        have, want = _audio_files(dest), _audio_files(src)
        for fn, size in want.items():
            if have.get(fn) != size:
                shutil.copy2(src / fn, dest / fn)
        for fn in have.keys() - want.keys():
            (dest / fn).unlink()
        return self.describe(src)
