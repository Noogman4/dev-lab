"""A local read-only index of radio recordings and their title histories."""

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import re
import stat
import unicodedata

from netmon.core.import_limits import load_bounded_json

_METADATA_BYTES = 16 * 1024 * 1024
_TEMPORARY_PREFIX = ".netmon-aufnahme-pruefung-"


def _search_text(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return re.sub(
        r"[\W_]+",
        " ",
        "".join(char for char in decomposed if not unicodedata.combining(char)),
    )


def _metadata_text(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value[:1024].replace("\0", " ").split())


@dataclass(frozen=True)
class Recording:
    path: str
    relative_path: str
    source: str
    timestamp: float
    search_text: str
    titles: tuple[tuple[str, str], ...]


def _recording(path, root, modified):
    try:
        metadata = load_bounded_json(
            path.with_suffix(".json"), _METADATA_BYTES, max_containers=8192
        )
    except (OSError, ValueError):
        metadata = {}
    if (
        not isinstance(metadata, dict)
        or metadata.get("audio_file", path.name) != path.name
    ):
        metadata = {}
    relative = path.relative_to(root)
    source = _metadata_text(metadata.get("station_name"))
    if not source and relative.parent != Path("."):
        source = str(relative.parent)
    timestamp = modified
    started_at = metadata.get("started_at")
    if isinstance(started_at, str):
        try:
            timestamp = datetime.fromisoformat(started_at).timestamp()
        except (ValueError, OverflowError, OSError):
            pass
    titles = {}
    history = metadata.get("titles")
    if isinstance(history, list):
        for item in history:
            if not isinstance(item, dict):
                continue
            title = _metadata_text(item.get("title"))
            artist = _metadata_text(item.get("artist"))
            if title:
                display = f"{artist} – {title}" if artist else title
                titles.setdefault(display, _search_text(display))
    return Recording(
        str(path),
        str(relative),
        source,
        timestamp,
        _search_text(f"{relative} {source}"),
        tuple(titles.items()),
    )


def scan(root, extensions, cancelled):
    """Return recordings newest first and indicate whether a folder was unreadable."""
    root = Path(root)
    recordings = []
    incomplete = False

    def unreadable(_error):
        nonlocal incomplete
        incomplete = True

    for folder, directories, files in os.walk(root, onerror=unreadable):
        directories[:] = [
            name for name in directories if not name.startswith(_TEMPORARY_PREFIX)
        ]
        for name in files:
            if cancelled.is_set():
                return (), incomplete
            path = Path(folder, name)
            if path.suffix.lower() not in extensions or name.startswith(
                _TEMPORARY_PREFIX
            ):
                continue
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            except OSError as error:
                unreadable(error)
                continue
            if stat.S_ISREG(info.st_mode):
                recordings.append(_recording(path, root, info.st_mtime))
        if cancelled.is_set():
            return (), incomplete
    recordings.sort(key=lambda item: (-item.timestamp, item.relative_path.casefold()))
    return tuple(recordings), incomplete


def search(recordings, query, *, source=None, since=None):
    """Return the matching recordings and one useful title per recording."""
    terms = _search_text(query).split()
    for item in recordings:
        if source is not None and item.source != source:
            continue
        if since is not None and item.timestamp < since:
            continue
        remaining = [term for term in terms if term not in item.search_text]
        if not remaining:
            title = next(
                (
                    label
                    for label, text in item.titles
                    if all(term in text for term in terms)
                ),
                "",
            )
            yield item, title
            continue
        for title, title_text in item.titles:
            if all(term in title_text for term in remaining):
                yield item, title
                break
