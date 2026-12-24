"""Reader maintenance builds and upgrade order, without changing system packages."""

from copy import deepcopy
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "9797a77" + "0" * 33
OLD = "0.1.0~dev0+git.20261222.9797a77+qt1"


@pytest.fixture
def update(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_netmon_reader_update

    return build_netmon_reader_update


def test_same_day_upgrade_order_and_legacy_migration(update):
    first = update.next_version(OLD, COMMIT, 1)
    second = update.next_version(first, COMMIT, 2)
    assert update.runtime.reader_revision(second, COMMIT) == 2
    for suffix in ("", update.SUFFIX):
        update.require_upgrade(first + suffix, OLD + suffix)
        update.require_upgrade(second + suffix, first + suffix)
        update.require_upgrade(
            first + suffix, "0.1.0~dev0+git.20261222.9999999+qt1" + suffix
        )
        update.require_upgrade(
            "0.1.0~dev0+reader.10.g0000000" + suffix,
            "0.1.0~dev0+reader.9.gfffffff" + suffix,
        )


def test_new_reader_commit_keeps_the_existing_build_counter(update):
    previous = update.next_version(OLD, COMMIT, 3)
    successor = "b" * 40
    assert update.next_version(previous, COMMIT, 4, source_commit=successor) == (
        "0.1.0~dev0+reader.4.gbbbbbbb"
    )
    with pytest.raises(ValueError, match="Bauzähler"):
        update.next_version(previous, COMMIT, 3, source_commit=successor)


def test_reader_update_resolves_an_exact_commit(update, tmp_path, monkeypatch):
    candidate = "b" * 40
    info = {"commit": COMMIT, "tag": "pinned"}
    queried = []

    def resolve(*args):
        queried.append(args[-1])
        return candidate

    monkeypatch.setattr(update, "query", resolve)
    assert update.resolve_source(tmp_path, info, candidate) == candidate
    assert queried == [candidate + "^{commit}"]
    with pytest.raises(ValueError, match="Vollständiger"):
        update.resolve_source(tmp_path, info, "main")
    assert queried == [candidate + "^{commit}"]


@pytest.mark.parametrize("revision", [-1, 0, 1, 2])
def test_counter_rollback_rejected(update, revision):
    with pytest.raises(ValueError, match="Bauzähler"):
        update.next_version(update.next_version(OLD, COMMIT, 2), COMMIT, revision)


@pytest.mark.parametrize(
    "version,commit",
    [
        (OLD, "a" * 40),
        (OLD, COMMIT[:7]),
        ("1.0", COMMIT),
        ("0.1.0~dev0+reader.01.g9797a77", COMMIT),
        ("0.1.0~dev0+reader.1.g0000000", COMMIT),
        ("0.1.0~dev0+reader.1.g9797a77+standalone4", COMMIT),
    ],
)
def test_version_and_source_must_agree(update, version, commit):
    with pytest.raises(ValueError):
        update.next_version(version, commit, 10)


@pytest.mark.parametrize(
    "modified", ["absent", "downgrade", "architecture", "owner", "file", "digest"]
)
def test_unexplained_host_changes_rejected(update, modified):
    host = update.runtime.load_inventory()["host"]
    new = deepcopy(host)
    name = "libssl3t64:amd64"
    if modified == "absent":
        del new["packages"][name]
    elif modified == "downgrade":
        new["packages"][name]["version"] = "0.0.1"
    elif modified == "architecture":
        new["packages"][name]["architecture"] = "i386"
    elif modified == "owner":
        new["files"]["libssl.so.3"]["package"] = "another"
    elif modified == "file":
        del new["files"]["libssl.so.3"]
    else:
        new["files"]["libssl.so.3"]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        update.check_transition(host, new)


def test_newer_system_library_is_reported(update):
    host = update.runtime.load_inventory()["host"]
    new = deepcopy(host)
    name = "libssl3t64:amd64"
    new["packages"][name]["version"] += "+security1"
    new["files"]["libssl.so.3"]["sha256"] = "0" * 64
    update.check_transition(host, new)
    assert set(update.changes(host["packages"], new["packages"])) == {name}
    assert set(update.changes(host["files"], new["files"])) == {"libssl.so.3"}


@pytest.mark.parametrize(
    "rows",
    ["", "other  package\n", "old  package\n" * 2, "old  package\nother  package\n"],
)
def test_pin_replacement_is_unambiguous(update, tmp_path, rows):
    pin = tmp_path / "pins"
    pin.write_text(rows)
    with pytest.raises(ValueError):
        update.replace_pin(pin, "package", "old", "new")
    assert pin.read_text() == rows


def test_preserve_other_pins(update, tmp_path):
    pin = tmp_path / "pins"
    pin.write_text("old  package\nold  browser\n")
    update.replace_pin(pin, "package", "old", "new")
    assert pin.read_text() == "new  package\nold  browser\n"


def test_replace_pin_can_use_a_distinct_candidate_path(update, tmp_path):
    pin = tmp_path / "pins"
    pin.write_text("old  dist/reader.deb\nother  dist/browser.deb\n")
    update.replace_pin(
        pin, "dist/reader.deb", "old", "new", proposed_name="dist/new/reader.deb"
    )
    assert pin.read_text() == "new  dist/new/reader.deb\nother  dist/browser.deb\n"


def test_update_never_merges_with_existing_directory(update, tmp_path):
    with pytest.raises(FileExistsError):
        update.build(tmp_path, tmp_path, tmp_path, 1)
    assert not list(tmp_path.iterdir())


def test_wrong_git_tag_stops_before_output(update, tmp_path, monkeypatch):
    monkeypatch.setattr(update, "query", lambda *_: "b" * 40)
    with pytest.raises(ValueError, match="Tag"):
        update.build(tmp_path, tmp_path, tmp_path / "output", 999)
    assert not (tmp_path / "output").exists()


def test_package_comparison_checks_control_files_links_modes_and_content(
    update, tmp_path
):
    tree = tmp_path / "package"
    (tree / "DEBIAN").mkdir(parents=True)
    control = tree / "DEBIAN/control"
    control.write_text(
        "Package: reader-test\nVersion: 1\nArchitecture: amd64\nMaintainer: Test <test@example.org>\nDescription: fixture\n"
    )

    def capture(version):
        output = tmp_path / f"{version}.deb"
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", tree, output], check=True
        )
        return update.package_files(output)

    (tree / "data").write_bytes(b"first")
    (tree / "launcher").symlink_to("data")
    (tree / "script").write_bytes(b"same")
    (tree / "script").chmod(0o644)
    before = capture(1)
    (tree / "launcher").rename(tree / "previous")
    (tree / "launcher").symlink_to("new")
    (tree / "script").chmod(0o755)
    (tree / "data").write_bytes(b"second")
    control.write_text(control.read_text().replace("Version: 1", "Version: 2"))
    after = capture(2)
    diff = update.changes(before, after)
    assert set(diff) == {"data", "previous", "launcher", "script", "DEBIAN/control"}
    assert diff["launcher"]["after"]["target"] == "new"
    assert diff["previous"]["before"] is None
    assert update.changes(after, before)["previous"]["after"] is None


def test_timer_only_checks_local_inputs():
    units = ROOT / "packaging/maintenance"
    service = (units / "netmon-reader-check@.service").read_text()
    timer = (units / "netmon-reader-check@.timer").read_text()
    assert "WorkingDirectory=%f" in service
    assert [line for line in service.splitlines() if line.startswith("Exec")] == [
        f"ExecStart=/usr/bin/python3 -IB scripts/netmon_reader_runtime.py --check-{check}"
        for check in ("updates", "host")
    ]
    assert "OnCalendar=daily" in timer
    assert "Persistent=true" in timer


def test_standalone_reader_normalizes_shared_directory(update, monkeypatch, tmp_path):
    builder = update.standalone
    checked = []

    def fixture(source, tree, *_):
        directory = tree / "usr/lib"
        directory.mkdir(parents=True)
        directory.chmod(0o770)

    def inspect(command, **kwargs):
        checked.append((command[-2] / "usr/lib").stat().st_mode & 0o777)

    monkeypatch.setattr(builder, "stage", fixture)
    data = {
        "reader_commit": COMMIT,
        "reader_version": update.next_version(OLD, COMMIT, 1),
    }
    monkeypatch.setattr(builder.subprocess, "run", inspect)
    monkeypatch.setattr(builder, "check_qt_deb", lambda *args, **kwargs: None)
    builder.build_package(
        tmp_path / "input", tmp_path / "output", update.READER, update.LAYOUT, data
    )
    assert checked == [0o755]


def test_download_labels_follow_proposed_version_and_size(
    update, tmp_path, monkeypatch
):
    original = tmp_path / "original"
    tree = tmp_path / "proposal"
    deb = tmp_path / "reader.deb"
    with deb.open("wb") as stream:
        stream.truncate(4_000_000)
    monkeypatch.setattr(update, "ROOT", original)
    for folder in ("site", "site/en"):
        (original / folder).mkdir(parents=True)
        for filename in ("downloads.html", "download1.html"):
            (original / folder / filename).write_text(
                f"Standalone · {OLD}{update.SUFFIX}</p>id=linux-command-reader&amp;"
                "<small>Linux · amd64 · 66 MB</small><small>Linux · amd64 · 66 MB</small>"
            )
    update.update_pages(tree, OLD, "new", deb)
    assert len(list(tree.rglob("*.html"))) == 4
    for target in tree.rglob("*.html"):
        assert f"Standalone · new{update.SUFFIX}" in target.read_text()
        assert "4 MB</small><small>Linux · amd64 · 66 MB" in target.read_text()
        assert OLD in (original / target.relative_to(tree)).read_text()


def test_reader_update_build_tools_in_release_snapshot(update):
    import netmon_release_source

    for name in (
        "build_netmon_reader_update.py",
        "netmon_component_build.sh",
        "netmon_reader_runtime.py",
        "rebuild_netmon_components.sh",
        "build_netmon_standalone_download_debs.py",
    ):
        assert "scripts/" + name in netmon_release_source.RELEASE_INPUTS
