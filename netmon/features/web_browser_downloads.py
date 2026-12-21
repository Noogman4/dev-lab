"""Expose the protected browser's download folder through GTK bookmarks."""

import fcntl
import os
from pathlib import Path
import secrets
import stat
from urllib.parse import unquote_to_bytes

from netmon.core.private_logs import (
    _check_file,
    _open_file,
    ensure_private_log_directory,
)
from netmon.core.state import netmon_state_path

BOOKMARK_NAME = "NetMon-Downloads"
_MAX_BOOKMARK_BYTES = 1024 * 1024
_DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC


def download_directory(*, create=False):
    path = Path(netmon_state_path()).absolute() / "web-browser" / "downloads"
    if create:
        ensure_private_log_directory(path)
    return path


def _gtk_config_dir():
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    if not config.is_absolute():
        config = Path.home() / ".config"
    return config / "gtk-3.0"


def _read_bookmarks(directory, name):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    try:
        fd = os.open(name, flags, dir_fd=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        _check_file(info)
        content = source.read(_MAX_BOOKMARK_BYTES + 1)
    if len(content) > _MAX_BOOKMARK_BYTES:
        raise ValueError("Oversized bookmarks file")
    return content, stat.S_IMODE(info.st_mode) & 0o777


def _legacy_bookmarks():
    # Nautilus can still load this file when the GTK bookmarks file is absent.
    directory = os.open(Path.home(), _DIRECTORY_FLAGS)
    try:
        legacy = _read_bookmarks(directory, ".gtk-bookmarks")
        return legacy[0] if legacy is not None else b""
    finally:
        os.close(directory)


def _matches(line, uri):
    location = line.rstrip(b"\r\n").partition(b" ")[0]
    return unquote_to_bytes(location).rstrip(b"/") == unquote_to_bytes(uri)


def bookmark_enabled():
    uri = download_directory().as_uri().encode("ascii")
    try:
        directory = os.open(_gtk_config_dir(), _DIRECTORY_FLAGS)
    except FileNotFoundError:
        current = None
    else:
        try:
            current = _read_bookmarks(directory, "bookmarks")
        finally:
            os.close(directory)
    content = current[0] if current is not None else _legacy_bookmarks()
    return any(_matches(line, uri) for line in content.splitlines())


def set_bookmark_enabled(enabled):
    uri = download_directory(create=enabled).as_uri().encode("ascii")
    parent = _gtk_config_dir()
    parent.mkdir(parents=True, exist_ok=True)
    directory = os.open(parent, _DIRECTORY_FLAGS)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        original = _read_bookmarks(directory, "bookmarks")
        content = original[0] if original is not None else _legacy_bookmarks()
        without_bookmark = b"".join(
            line
            for line in content.splitlines(keepends=True)
            if not _matches(line, uri)
        )
        already_present = without_bookmark != content
        if enabled == already_present:
            return
        updated = without_bookmark
        if enabled:
            if content and not content.endswith(b"\n"):
                updated += b"\n"
            updated += uri + b" " + BOOKMARK_NAME.encode("ascii") + b"\n"
        _replace_bookmarks(directory, original, updated)
    finally:
        os.close(directory)


def _replace_bookmarks(directory, original, updated):
    if len(updated) > _MAX_BOOKMARK_BYTES:
        raise ValueError("Oversized bookmarks file")
    temporary = f".netmon-bookmarks-{secrets.token_hex(8)}.tmp"
    fd = _open_file(directory, temporary, "x")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(updated)
            if original is not None:
                os.fchmod(handle.fileno(), original[1])
        if _read_bookmarks(directory, "bookmarks") != original:
            raise OSError("Bookmarks changed while being updated")
        os.replace(temporary, "bookmarks", src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        try:
            os.unlink(temporary, dir_fd=directory)
        except FileNotFoundError:
            pass
