import json
import os
from threading import Event

from netmon.core import radio_recording_catalog as catalog


def test_recording_lookup_keeps_distinct_tracks_and_skips_temporary_files(tmp_path):
    root = tmp_path / "recordings"
    root.mkdir()
    station = root / "Station"
    station.mkdir()
    audio = station / "session.MP3"
    audio.touch()
    audio.with_suffix(".json").write_text(
        json.dumps(
            {
                "audio_file": audio.name,
                "station_name": "Studio",
                "started_at": "2026-01-01T00:00:00Z",
                "titles": [
                    {"title": "Björk – Jóga"},
                    {"title": "Nina Simone – Sinnerman"},
                ],
            }
        )
    )
    temporary = root / ".netmon-aufnahme-pruefung-123"
    temporary.mkdir()
    (temporary / "private.mp3").touch()
    root.joinpath("alias.mp3").symlink_to(audio)
    root.joinpath("loop").symlink_to(root, target_is_directory=True)
    os.mkfifo(root / "pipe.mp3")
    records, incomplete = catalog.scan(root, {".mp3"}, Event())
    assert not incomplete
    assert len(records) == 1
    assert records[0].relative_path == "Station/session.MP3"
    assert [
        (item.path, title)
        for item, title in catalog.search(records, "bjork joga studio")
    ] == [(str(audio), "Björk – Jóga")]
    assert list(catalog.search(records, "joga sinnerman")) == []
    assert list(catalog.search(records, "joga", source="other")) == []
    assert list(catalog.search(records, "joga", since=records[0].timestamp + 1)) == []


def test_recordings_remain_searchable_when_sidecars_are_unusable(tmp_path):
    for name in ("Artist_First Song", "Artist_Second Song", "Artist_Legacy Song"):
        (tmp_path / f"{name}.mp3").touch()
    tmp_path.joinpath("Artist_First Song.json").write_text("{broken")
    os.mkfifo(tmp_path / "Artist_Second Song.json")
    tmp_path.joinpath("Artist_Legacy Song.json").write_text(
        json.dumps({"audio_file": "different.mp3", "titles": [{"title": "Ignored"}]})
    )
    records, incomplete = catalog.scan(tmp_path, {".mp3"}, Event())
    assert not incomplete
    assert len(list(catalog.search(records, "artist song"))) == 3
    assert list(catalog.search(records, "ignored")) == []
