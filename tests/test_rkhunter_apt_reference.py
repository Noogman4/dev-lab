import hashlib
import io
from pathlib import Path
import sys
import tarfile
from types import SimpleNamespace

import pytest

from netmon.core import rkhunter_apt_reference as reference

TRACKED = "/usr/bin/test-program"
OTHER = "/usr/bin/other-program"
HEADERS = (
    b"Hash:/usr/bin/sha256sum\nAttributes:Stored\nFormatVersion:1\nOS:test baseline\n"
)
OLD = ("a" * 64, 0o755, 0, 0, 4, 101, 1000)
NEW = ("b" * 64, 0o755, 0, 0, 8, 102, 2000)


def row(path, record):
    checksum, mode, uid, gid, size, inode, mtime = record
    return f"File:0:{path}:{checksum}:{inode}:{mode:o}:{uid}:{gid}:{size}:{mtime}::0::\n".encode()


def test_parses_plain_file_records_and_excludes_symbolic_links():
    data = (
        HEADERS
        + row(TRACKED, OLD)
        + row(OTHER, OLD).replace(b"::0::", b"::0:/usr/bin/link-target:")
    )
    assert reference.tracked_files(data) == {TRACKED: OLD}


@pytest.mark.parametrize(
    "trusted, matches_sha, had_clean_baseline",
    [
        (True, True, True),
        (True, False, True),
        (False, True, True),
        (True, True, False),
    ],
)
def test_prepare_only_accepts_trusted_matching_archives_for_clean_files(
    monkeypatch, trusted, matches_sha, had_clean_baseline
):
    upgrade = SimpleNamespace(
        ver_str="2", arch="amd64", file_list=[("package-file", 10)]
    )
    package = SimpleNamespace(
        current_ver=SimpleNamespace(ver_str="1"), version_list=[upgrade]
    )
    index = SimpleNamespace(is_trusted=trusted)
    records = SimpleNamespace(
        lookup=lambda _: True, sha256_hash="valid" if matches_sha else "wrong"
    )
    monkeypatch.setitem(
        sys.modules,
        "apt_pkg",
        SimpleNamespace(
            init=lambda: None,
            config=SimpleNamespace(set=lambda *_args: None),
            Cache=lambda _: {"example:amd64": package},
            SourceList=lambda: SimpleNamespace(
                read_main_list=lambda: None,
                find_index=lambda _: index,
            ),
            PackageRecords=lambda _: records,
            version_compare=lambda _a, _b: 1,
        ),
    )
    monkeypatch.setattr(
        reference, "live_record", lambda _path: OLD if had_clean_baseline else NEW
    )
    monkeypatch.setattr(
        reference,
        "run",
        lambda *args: (
            "example\namd64\n2" if args[0].endswith("dpkg-deb") else TRACKED
        ),
    )
    monkeypatch.setattr(reference, "digest", lambda _path: "valid")
    payload = (*NEW[:5], NEW[6])
    inspected = []

    def inspect(path, wanted):
        inspected.append(path)
        assert wanted == {TRACKED}
        return {TRACKED: payload}

    monkeypatch.setattr(reference, "archive_records", inspect)
    archive = Path("/var/cache/apt/archives/example_2_amd64.deb")
    changes = reference.expected_changes([archive], {TRACKED: OLD})
    expected = trusted and matches_sha and had_clean_baseline
    assert changes == ({TRACKED: ["example:amd64", "2", payload]} if expected else {})
    assert inspected == ([archive] if expected else [])


def test_archive_is_read_as_data_and_only_matching_regular_members_are_used(
    monkeypatch,
):
    content = b"harmless package payload"
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        member = tarfile.TarInfo("./usr/bin/test-program")
        member.size = len(content)
        member.mode = 0o4755
        member.mtime = 1234
        tar.addfile(member, io.BytesIO(content))
        link = tarfile.TarInfo("./usr/bin/other-program")
        link.type = tarfile.SYMTYPE
        link.linkname = "/etc/shadow"
        tar.addfile(link)

    def run(args, stdout, **_kwargs):
        assert args[1] == "--fsys-tarfile"
        stdout.write(archive.getvalue())

    monkeypatch.setattr(reference.subprocess, "run", run)
    assert reference.archive_records(Path("test.deb"), {TRACKED, OTHER}) == {
        TRACKED: (hashlib.sha256(content).hexdigest(), 0o4755, 0, 0, len(content), 1234)
    }


@pytest.mark.parametrize(
    "state, current, updated",
    [
        ("installed\n2", NEW, True),
        ("installed\n1", NEW, False),
        ("half-configured\n2", NEW, False),
        ("installed\n2", (*NEW[:1], 0o7555, *NEW[2:]), False),
        ("installed\n2", OLD, False),
    ],
)
def test_post_checks_package_and_exact_file_content_and_metadata(
    monkeypatch, state, current, updated
):
    monkeypatch.setattr(reference, "run", lambda *_args: state)
    monkeypatch.setattr(reference, "live_record", lambda _path: current)
    changes = {TRACKED: ["example:amd64", "2", (*NEW[:5], NEW[6])]}
    assert reference.changed_and_installed(changes, {TRACKED: OLD}) == (
        {TRACKED: NEW} if updated else {}
    )


@pytest.mark.parametrize("reference_changed", [False, True])
def test_publish_preserves_unselected_entries_and_original_backup(
    monkeypatch, tmp_path, reference_changed
):
    database = tmp_path / "rkhunter.dat"
    (tmp_path / "i18n").mkdir()
    original = HEADERS + row(TRACKED, OLD) + row(OTHER, OLD)
    database.write_bytes(original)
    monkeypatch.setattr(reference, "DATABASE", database)
    monkeypatch.setattr(reference, "database_bytes", database.read_bytes)
    monkeypatch.setattr(reference, "live_record", lambda _path: NEW)

    def vendor(*args, **_kwargs):
        assert args[-2:] == ("--propupd", TRACKED)
        stage = Path(args[2])
        assert stage != database.parent
        (stage / "rkhunter.dat").write_bytes(
            HEADERS.replace(b"test baseline", b"other OS")
            + row(TRACKED, NEW)
            + row(OTHER, NEW)
        )
        if reference_changed:
            database.write_bytes(b"Different existing database.")

    monkeypatch.setattr(reference, "run", vendor)
    backup = tmp_path / "rkhunter.dat.netmon-apt.bak"
    if reference_changed:
        with pytest.raises(ValueError, match="changed"):
            reference.refresh_files(original, {TRACKED: NEW})
        assert not backup.exists()
        assert database.read_bytes() == b"Different existing database."
    else:
        reference.refresh_files(original, {TRACKED: NEW})
        assert database.read_bytes() == HEADERS + row(TRACKED, NEW) + row(OTHER, OLD)
        assert backup.read_bytes() == original


def test_prepare_and_apply_consume_the_same_apt_transaction(monkeypatch, tmp_path):
    archive = tmp_path / "archives" / "example_2_amd64.deb"
    archive.parent.mkdir()
    archive.touch()
    database = tmp_path / "rkhunter.dat"
    original = HEADERS + row(TRACKED, OLD)
    database.write_bytes(original)
    monkeypatch.setattr(reference, "DATABASE", database)
    monkeypatch.setattr(reference, "CACHE", archive.parent)
    monkeypatch.setattr(reference, "STATE", tmp_path / "state")
    monkeypatch.setattr(reference.os, "getuid", lambda: 0)
    monkeypatch.setattr(reference.os, "geteuid", lambda: 0)
    monkeypatch.setattr(reference, "protected", lambda path, _kind: path.lstat())
    monkeypatch.setattr(reference.sys, "stdin", io.StringIO(str(archive) + "\n"))

    changes = {TRACKED: ["example:amd64", "2", [*NEW[:5], NEW[6]]]}
    monkeypatch.setattr(reference, "expected_changes", lambda *_args: changes)
    monkeypatch.setattr(reference, "run", lambda *_args: "installed\n2")
    monkeypatch.setattr(reference, "live_record", lambda _path: NEW)
    updates = []
    monkeypatch.setattr(reference, "refresh_files", lambda *args: updates.append(args))
    reference.main("prepare")
    reference.main("apply")
    reference.main("apply")

    assert updates == [(original, {TRACKED: NEW})]
    assert list(reference.STATE.iterdir()) == []


def test_pre_and_post_hooks_share_the_outer_apt_process(monkeypatch, tmp_path):
    for pid, parent, start, command in (
        (10, 1, 100, "shell"),
        (20, 10, 200, "apt-get"),
        (30, 20, 300, "apt-get"),
    ):
        process = tmp_path / str(pid)
        process.mkdir()
        (process / "exe").symlink_to(Path("/usr/bin") / command)
        (process / "cmdline").write_bytes(command.encode())
        (process / "stat").write_text(
            f"{pid} ({command}) S {parent} " + "0 " * 17 + str(start)
        )
    monkeypatch.setattr(
        reference, "Path", lambda path: tmp_path / path.removeprefix("/proc/")
    )
    monkeypatch.setattr(reference.os, "getppid", lambda: 20)
    before = reference.transaction_id()
    monkeypatch.setattr(reference.os, "getppid", lambda: 30)
    assert reference.transaction_id() == before == "20-200"
