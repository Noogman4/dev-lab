"""Exercise the signed-repository and fixed-package updater boundaries."""

import fcntl
import json
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
from ipaddress import ip_network
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from netmon.core import mozilla_esr_apt as apt
from netmon.modules.secure_browser import network_policy

VERSION = "153.9.0esr~build1"
NEXT_VERSION = "153.10.0esr~build1"
BOOT_ID = "11111111-1111-1111-1111-111111111111"
NEXT_BOOT = "22222222-2222-2222-2222-222222222222"


def test_candidate_uses_only_private_mozilla_repository(monkeypatch):
    calls = []
    data = (
        f"Package: firefox-esr\nVersion: {VERSION}\nArchitecture: amd64\n"
        f"Maintainer: {apt.MAINTAINER}\nSize: 90231\nSHA256: {'a' * 64}\n"
    )

    def command(program, *args, repository=None):
        calls.append((program, args))
        if program == "dpkg":
            return "amd64\n"
        assert repository is not None
        source = (repository / "etc/mozilla.sources").read_text()
        assert f"URIs: {apt.REPOSITORY}\n" in source
        assert f"Signed-By: {repository}/mozilla.asc {apt.FINGERPRINT}\n" in source
        assert 'Dir::Etc::sourceparts "-";' in (repository / "apt.conf").read_text()
        if args[0] == "policy":
            return f"firefox-esr:\n  Candidate: {VERSION}\n"
        return data if args[0] == "show" else ""

    monkeypatch.setattr(apt, "_command", command)
    monkeypatch.setattr(
        apt,
        "urlopen",
        lambda *_args, **_kwargs: BytesIO(b"-----BEGIN PGP PUBLIC KEY BLOCK-----\n"),
    )
    assert apt.available_package() == apt.Candidate(VERSION, "amd64", 90231, "a" * 64)
    assert calls == [
        ("dpkg", ("--print-architecture",)),
        ("apt-get", ("update",)),
        ("apt-cache", ("policy", "firefox-esr:amd64")),
        ("apt-cache", ("show", f"firefox-esr:amd64={VERSION}")),
    ]


@pytest.mark.parametrize("tampered", [False, True])
def test_download_is_copied_and_verified_before_apt_install(
    monkeypatch, tmp_path, tampered
):
    content = b"official Mozilla package"
    candidate = apt.Candidate(
        VERSION, "amd64", len(content), sha256(content).hexdigest()
    )
    monkeypatch.setattr(apt.os, "chown", lambda *_args: None)
    monkeypatch.setattr(apt.pwd, "getpwnam", lambda _name: SimpleNamespace(pw_uid=100))

    def download(program, *args, repository, cwd, timeout):
        assert (program, args) == (
            "apt-get",
            ("download", f"firefox-esr:amd64={VERSION}"),
        )
        assert repository == tmp_path
        data = b"!" + content[1:] if tampered else content
        (cwd / "firefox-esr_download.deb").write_bytes(data)

    monkeypatch.setattr(apt, "_command", download)
    if tampered:
        with pytest.raises(ValueError, match="Prüfsumme"):
            apt._verified_deb(tmp_path, candidate)
    else:
        deb = apt._verified_deb(tmp_path, candidate)
        assert deb == tmp_path / "firefox-esr.deb"
        assert deb.read_bytes() == content


@pytest.fixture
def runtime_store(monkeypatch, tmp_path):
    store = tmp_path / "store"
    store.mkdir(mode=0o755)
    monkeypatch.setattr(apt, "_ROOT_UID", os.getuid())
    monkeypatch.setattr(apt, "RUNTIME_STORE", store)
    monkeypatch.setattr(apt, "_runtime_store", lambda **_: store)
    previous = os.umask(0o022)
    try:
        yield store
    finally:
        os.umask(previous)


def _make_runtime(path, release):
    path.mkdir(parents=True)
    for name in ("firefox", "firefox-bin"):
        (path / name).write_text(f"fixture for {release}")
        (path / name).chmod(0o755)
    (path / "platform.ini").write_text(f"[Build]\nMilestone={release}\n")
    return path


def test_update_lock_is_private_and_serializes_writers(runtime_store):
    with apt._update_lock(runtime_store):
        assert (runtime_store / "update.lock").stat().st_mode & 0o777 == 0o600
        with pytest.raises(BlockingIOError):
            with apt._update_lock(runtime_store):
                pytest.fail("A second updater entered the same transaction")
    assert apt.active_runtime() is None


@pytest.fixture
def fake_update(monkeypatch, tmp_path, runtime_store):
    state = SimpleNamespace(
        offer=VERSION,
        installed=None,
        fail=False,
        installs=0,
        boot=BOOT_ID,
        suite_status="install installed",
    )

    @contextmanager
    def repository():
        yield tmp_path, "amd64"

    def command(program, *args, **_kwargs):
        if program == "dpkg-query":
            assert args == ("-W", "-f=${db:Status-Want} ${db:Status-Status}", "netmon")
            return state.suite_status
        if program == "dpkg-deb":
            assert args[:2] == ("--extract", str(tmp_path / "firefox-esr.deb"))
            candidate = apt.Candidate(state.offer, "amd64", 64, "b" * 64)
            _make_runtime(
                Path(args[2]) / "usr/lib/firefox-esr",
                ".".join(map(str, candidate.release)),
            )
            return
        assert program == "apt-get"
        assert "--no-remove" in args
        assert args[-2:] == ("install", str(tmp_path / "firefox-esr.deb"))
        if state.fail:
            raise RuntimeError("simulated package installation failure")
        state.installed = state.offer
        state.installs += 1

    monkeypatch.setattr(apt.os, "geteuid", lambda: 0)
    monkeypatch.setattr(apt, "_repository", repository)
    monkeypatch.setattr(
        apt,
        "_candidate",
        lambda *_args: apt.Candidate(state.offer, "amd64", 64, "b" * 64),
    )
    monkeypatch.setattr(apt, "_verified_deb", lambda work, _: work / "firefox-esr.deb")
    monkeypatch.setattr(apt, "installed_package", lambda: state.installed)
    monkeypatch.setattr(apt, "_command", command)
    monkeypatch.setattr(apt, "_boot_id", lambda: state.boot)
    monkeypatch.setattr(
        apt, "newer_than", lambda lhs, rhs: lhs == NEXT_VERSION and rhs == VERSION
    )
    return state


def test_update_keeps_live_runtime_and_publishes_next_one(fake_update, tmp_path):
    with pytest.raises(ValueError, match="Paketangebot"):
        apt._install(NEXT_VERSION)
    assert not fake_update.installs
    apt._install(VERSION)
    original = apt.active_runtime()
    original_content = (original.directory / "firefox").read_bytes()
    fake_update.offer = NEXT_VERSION
    # A descriptor on the retired coordination file cannot delay publication.
    with (tmp_path / "legacy.lock").open("w+") as source:
        fcntl.flock(source, fcntl.LOCK_SH)
        apt._install(NEXT_VERSION)
    active = apt.active_runtime()
    assert active.version == NEXT_VERSION
    assert apt.runtime_version(active.directory) == (153, 10, 0)
    assert (original.directory / "firefox").read_bytes() == original_content


def test_failed_apt_install_keeps_published_runtime(fake_update):
    apt._install(VERSION)
    original = apt.active_runtime()
    fake_update.offer = NEXT_VERSION
    fake_update.fail = True
    with pytest.raises(RuntimeError, match="simulated"):
        apt._install(NEXT_VERSION)
    assert apt.active_runtime() == original
    assert (original.directory / "firefox").exists()


def test_same_version_repair_only_prunes_after_reboot(fake_update):
    apt._install(VERSION)
    original = apt.active_runtime()
    apt._install(VERSION, repair=True)
    repaired = apt.active_runtime()
    assert repaired.version == original.version
    assert repaired.directory != original.directory
    assert original.directory.exists()
    assert fake_update.installs == 2

    fake_update.boot = NEXT_BOOT
    apt._install(VERSION, repair=True)
    assert not original.directory.exists()
    assert repaired.directory.exists()
    assert apt.active_runtime().boot_id == NEXT_BOOT


def test_active_selection_reopens_after_atomic_replacement(runtime_store, monkeypatch):
    path = runtime_store / "active.json"
    path.write_text("retired")
    replacement = runtime_store / "next"
    replacement.write_text(
        json.dumps(
            {
                "version": VERSION,
                "runtime": "runtime-" + "a" * 32,
                "boot_id": BOOT_ID,
            }
        )
    )
    original = os.fstat
    links = []

    def replace_before_stat(fd):
        if not links:
            replacement.replace(path)
        info = original(fd)
        links.append(info.st_nlink)
        return info

    monkeypatch.setattr(os, "fstat", replace_before_stat)
    assert apt.active_runtime().version == VERSION
    assert links == [0, 1]
    (runtime_store / "alias").hardlink_to(path)
    with pytest.raises(apt.RuntimeStateError, match="nicht geschützt"):
        apt.active_runtime()


def test_repeated_repairs_are_bounded_until_reboot(fake_update):
    apt._install(VERSION)
    for _ in range(apt.MAX_GENERATIONS - 1):
        apt._install(VERSION, repair=True)
    active = apt.active_runtime()
    with pytest.raises(apt.RuntimeStateError, match="neu starten"):
        apt._install(VERSION, repair=True)
    assert apt.active_runtime() == active
    assert fake_update.installs == apt.MAX_GENERATIONS
    fake_update.boot = NEXT_BOOT
    apt._install(VERSION, repair=True)
    assert active.directory.exists()
    assert len(list(apt.RUNTIME_STORE.glob("runtime-*"))) == 2


def test_full_store_bounds_new_versions_until_reboot(fake_update, runtime_store):
    apt._install(VERSION)
    for _ in range(apt.MAX_GENERATIONS - 1):
        apt._install(VERSION, repair=True)
    active = apt.active_runtime()
    fake_update.offer = NEXT_VERSION
    with pytest.raises(apt.RuntimeStateError, match="neu starten"):
        apt._install(NEXT_VERSION)
    assert fake_update.installed == VERSION
    assert apt.active_runtime() == active

    fake_update.boot = NEXT_BOOT
    apt._install(NEXT_VERSION)
    assert apt.active_runtime().version == NEXT_VERSION
    assert active.directory.is_dir()
    assert len(list(runtime_store.glob("runtime-*"))) == 2


def test_full_legacy_store_with_invalid_selection_recovers_after_reboot(
    fake_update, runtime_store
):
    apt._install(VERSION)
    for _ in range(apt.MAX_GENERATIONS - 1):
        apt._install(VERSION, repair=True)
    copies = set(runtime_store.glob("runtime-*"))
    (runtime_store / apt.ACTIVE_FILE).write_text("{}")
    (runtime_store / apt.UPDATE_BOOT_FILE).unlink()

    with pytest.raises(apt.RuntimeStateError, match="neu starten"):
        apt._install(VERSION, repair=True)
    assert all(path.is_dir() for path in copies)

    fake_update.boot = NEXT_BOOT
    apt._install(VERSION, repair=True)
    assert not any(path.exists() for path in copies)
    assert set(runtime_store.glob("runtime-*")) == {apt.active_runtime().directory}


def test_package_removal_leaves_other_store_data_and_serializes_with_update(
    fake_update, runtime_store
):
    apt._install(VERSION)
    apt._install(VERSION, repair=True)
    copies = set(runtime_store.glob("runtime-*"))
    candidates = runtime_store / "candidates"
    candidates.mkdir()
    (candidates / "prepared.deb").write_bytes(b"separately managed build input")

    with apt._update_lock(runtime_store):
        with pytest.raises(BlockingIOError):
            apt._remove_cached_runtime()
    assert apt.active_runtime().directory in copies

    apt._remove_cached_runtime()
    apt._remove_cached_runtime()
    assert apt.active_runtime() is None
    assert not any(path.exists() for path in copies)
    assert not (runtime_store / apt.UPDATE_BOOT_FILE).exists()
    assert (
        candidates / "prepared.deb"
    ).read_bytes() == b"separately managed build input"


def test_update_cannot_repopulate_store_during_suite_removal(
    fake_update, runtime_store
):
    fake_update.suite_status = "deinstall installed"
    with pytest.raises(apt.RuntimeStateError, match="installierte NetMon-Suite"):
        apt._install(VERSION)
    assert not list(runtime_store.glob("runtime-*"))
    assert fake_update.installs == 0


def test_active_runtime_refuses_non_generation_selection(runtime_store):
    (runtime_store / "active.json").write_text(
        json.dumps({"version": VERSION, "runtime": "other", "boot_id": BOOT_ID})
    )
    with pytest.raises(apt.RuntimeStateError, match="ungültig"):
        apt.active_runtime()


def test_routed_destinations_are_included_without_blocking_split_default():
    routes = [
        {"dst": "default", "dev": "eth0"},
        {"dst": "0.0.0.0/1", "dev": "tun0"},
        {"dst": "128.0.0.0/1", "dev": "tun0"},
        {"dst": "41.7.0.0/16", "dev": "tun0"},
        {"dst": "62.3.0.0/16", "dev": "wg0"},
    ]
    blocked = set(network_policy._routed_networks(routes, ip_network("0.0.0.0/0")))
    assert blocked == {ip_network("41.7.0.0/16"), ip_network("62.3.0.0/16")}
