"""Reader provenance, release update checks and failure modes."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import netmon_reader_runtime

    return netmon_reader_runtime


@pytest.fixture
def project(runtime, tmp_path, monkeypatch):
    for relative in (
        runtime.MANIFEST,
        "packaging/release-assets.sha256",
        "packaging/component-sources.json",
        "packaging/component-wheels.sha256",
        "scripts/rebuild_netmon_components.sh",
        "scripts/netmon_reader_runtime.py",
    ):
        target = tmp_path / relative
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    monkeypatch.setattr(runtime, "ROOT", tmp_path)
    return tmp_path


def test_audited_runtime_is_fully_accounted_for(runtime):
    inventory = runtime.load_inventory()
    files = inventory["host"]["files"]
    packages = inventory["host"]["packages"]
    libs = {k: v for k, v in files.items() if k.startswith("lib")}
    extensions = {k for k in files if k.startswith(runtime.DYNLOAD + "/")}
    assert len(libs) == 91
    assert len({d["package"] for d in libs.values()}) == 84
    assert len(extensions) == 19
    assert len([name for name in files if name.startswith("stdlib/")]) == 570
    assert len(inventory["wheels"]) == 85
    assert set(inventory["runtime"]) == set(libs) | extensions | set(
        inventory["wheels"]
    ) | {"base_library.zip"}
    assert {"git", "dpkg", "python", "pip-seed", "ensurepip"} <= files.keys()
    assert {"libssl3t64:amd64", "libpython3.12t64:amd64"} <= packages.keys()
    assert all(record["version"] for record in packages.values())
    assert {
        name: (record["source"], record["package"])
        for name, record in files.items()
        if not record["source"].startswith("/usr/")
    } == {
        "stdlib/sitecustomize.py": (
            "/etc/python3.12/sitecustomize.py",
            "libpython3.12-minimal:amd64",
        )
    }


@pytest.mark.parametrize(
    "filename",
    [
        "reader-runtime.json",
        "component-wheels.sha256",
        "release-assets.sha256",
        "component-sources.json",
    ],
)
def test_mismatched_pin_fails(runtime, project, filename):
    target = project / "packaging" / filename
    if filename == "component-sources.json":
        info = json.loads(target.read_text())
        info[runtime.READER]["version"] = "0.0.0"
        target.write_text(json.dumps(info))
    elif filename == "release-assets.sha256":
        target.write_text("")
    else:
        target.write_bytes(target.read_bytes() + b" ")
    with pytest.raises(ValueError):
        runtime.load_inventory()


def test_linked_inventory_is_rejected(runtime, project):
    manifest = project / runtime.MANIFEST
    moved = manifest.rename(project / "manifest-copy")
    manifest.symlink_to(moved)
    with pytest.raises(ValueError, match="Pin"):
        runtime.load_inventory()


def test_proposed_inventory_uses_the_proposed_wheel_pins(runtime, project, monkeypatch):
    monkeypatch.setattr(runtime, "ROOT", ROOT)
    pins = project / runtime.WHEEL_PINS
    pins.write_text(pins.read_text() + "\n")
    data = json.loads((project / runtime.MANIFEST).read_text())
    data["wheels_sha256"] = runtime.sha(pins)
    (project / runtime.MANIFEST).write_text(json.dumps(data))
    sources = project / "packaging/component-sources.json"
    values = json.loads(sources.read_text())
    values[runtime.READER]["runtime_sha256"] = runtime.sha(project / runtime.MANIFEST)
    sources.write_text(json.dumps(values))

    assert runtime.load_inventory(root=project) == data
    assert runtime.load_inventory()["wheels_sha256"] != data["wheels_sha256"]


@pytest.mark.parametrize("kind", ["version", "digest", "owner", "seed", "stdlib"])
def test_host_changes_stop_rebuild(runtime, monkeypatch, kind):
    data = runtime.load_inventory()
    actual = runtime.load_inventory()["host"]
    files = actual["files"]
    if kind == "version":
        actual["packages"]["libssl3t64:amd64"]["version"] = "9.0.0"
    elif kind == "digest":
        files["libpython3.12.so.1.0"]["sha256"] = "0" * 64
    elif kind == "owner":
        files["libssl.so.3"]["package"] = "unknown"
    elif kind == "seed":
        files["pip-seed"]["sha256"] = "0" * 64
    else:
        files["stdlib/abc.py"]["sha256"] = "0" * 64
    monkeypatch.setattr(runtime, "build_host", lambda *_: actual)
    with pytest.raises(ValueError, match="Reader-Bauhost"):
        runtime.check_host(data)


def test_failed_host_check_precedes_build(runtime, project):
    # No wheel, Git object or live system package query is needed for this failure.
    (project / runtime.MANIFEST).write_text("{}")
    result = subprocess.run(
        [
            "bash",
            project / "scripts/rebuild_netmon_components.sh",
            project,
            project,
            project,
            project / "result",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Herkunftsnachweis" in result.stderr
    assert not (project / "result").exists()


@pytest.mark.parametrize("change", ["newer", "empty", "only_older", "epoch"])
def test_local_apt_evidence_required(runtime, monkeypatch, change):
    packages = {"sample:amd64": {"version": "1.0-9"}}
    listings = {
        "newer": ["1.0-9", "1.0-10"],
        "empty": [],
        "only_older": ["1.0-8"],
        "epoch": ["1.0-9", "1:0.1"],
    }
    rows = "".join(f"sample | {v} | repo amd64 Packages\n" for v in listings[change])
    monkeypatch.setattr(runtime, "query", lambda *_: rows)
    with pytest.raises(ValueError, match="sample"):
        runtime.check_updates({"host": {"packages": packages}})


def test_apt_older_versions_are_allowed_alongside_current(runtime, monkeypatch):
    monkeypatch.setattr(
        runtime, "query", lambda *_: "sample | 1.0-10 | repo\nsample | 1.0-9 | repo\n"
    )
    runtime.check_updates(
        {"host": {"packages": {"sample:amd64": {"version": "1.0-10"}}}}
    )


def test_inventory_sources_include_python_modules_outside_base_archive(
    runtime, monkeypatch
):
    def list_sources(*args):
        assert args == ("dpkg-query", "-L", *runtime.STDLIB_PACKAGES)
        return "\n".join(
            [
                "/usr/lib/python3.12/ssl.py",
                "/usr/lib/python3.12/http/client.py",
                "/usr/lib/python3.12/lib-dynload/example.so",
                "/usr/share/doc/libpython3.12-stdlib/example.py",
            ]
        )

    monkeypatch.setattr(runtime, "query", list_sources)
    assert runtime.standard_library_sources() == {"ssl.py", "http/client.py"}


@pytest.mark.parametrize("age", [None, -1, 3600, 48 * 3600 + 1])
def test_apt_freshness(runtime, monkeypatch, tmp_path, age):
    stamp = tmp_path / "update-success-stamp"
    now = 1_800_000_000
    monkeypatch.setattr(runtime, "APT_UPDATE_STAMP", stamp)
    monkeypatch.setattr(runtime.time, "time", lambda: now)
    if age is not None:
        stamp.touch()
        os.utime(stamp, (now - age, now - age))
    if age == 3600:
        runtime.check_apt_freshness()
    else:
        with pytest.raises(ValueError, match="APT-Listenabruf"):
            runtime.check_apt_freshness()


@pytest.mark.parametrize("apt_error", [False, True])
def test_maintenance_always_runs_host_check(runtime, monkeypatch, capsys, apt_error):
    data = {"host": {}}
    checked = []

    def updates(actual):
        assert actual is data
        if apt_error:
            raise subprocess.CalledProcessError(4, "apt-cache")

    monkeypatch.setattr(runtime, "check_apt_freshness", lambda: None)
    monkeypatch.setattr(runtime, "check_updates", updates)
    monkeypatch.setattr(runtime, "check_host", checked.append)
    assert runtime.check_maintenance(data) == int(apt_error)
    assert checked == [data]
    output = capsys.readouterr()
    assert "Reader-Bauhost: OK" in output.out
    assert ("APT-Paketstände" in output.err) is apt_error


@pytest.mark.parametrize("change", ["tamper", "remove", "extra", "symlink", "archive"])
def test_final_payload_must_match(runtime, tmp_path, change):
    library = tmp_path / "libssl.so.3"
    library.write_bytes(b"fixture")
    archive = tmp_path / "base_library.zip"
    archive.write_bytes(b"stdlib")
    data = {"runtime": runtime.native_files(tmp_path)}
    runtime.check_payload(tmp_path, data)
    if change == "tamper":
        library.write_bytes(b"different")
    elif change == "remove":
        library.unlink()
    elif change == "extra":
        (tmp_path / "unexpected").write_bytes(b"\x7fELF")
    elif change == "symlink":
        library.unlink()
        library.symlink_to(archive)
    else:
        archive.write_bytes(b"different")
    with pytest.raises(ValueError):
        runtime.check_payload(tmp_path, data)


def test_reader_lock_selects_wheel_with_identical_library(runtime, project):
    lines = []
    for version in ("6.11.3", "6.12.1"):
        path = project / f"pyside6_essentials-{version}-test.whl"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("lib/libicu.so", b"same")
        lines.append(f"{runtime.sha(path)}  {path.name}")
    (project / "packaging/component-wheels.sha256").write_text("\n".join(lines))
    files = {"libicu.so": hashlib.sha256(b"same").hexdigest()}
    lock = {"pyside6_essentials==6.12.1"}
    result = runtime.wheel_files(project, files, lock)
    assert result["libicu.so"]["wheel"] == path.name
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Wheel"):
        runtime.wheel_files(project, files, lock)


@pytest.mark.parametrize("standalone", [False, True])
def test_real_reader_payload(runtime, tmp_path, standalone):
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    [(digest, relative)] = [
        r.split()
        for r in pins
        if r.endswith("/linux-command-reader-amd64.deb")
        and ("/standalone-system/" in r) == standalone
    ]
    deb = ROOT / relative
    if not deb.exists():
        pytest.skip("External release input missing")
    assert runtime.sha(deb) == digest
    subprocess.run(["dpkg-deb", "-x", deb, tmp_path], check=True)
    name = runtime.READER + ("-standalone" if standalone else "")
    runtime.check_payload(
        tmp_path / "opt" / name / "_internal", runtime.load_inventory()
    )


def test_release_requires_apt_even_with_unrelated_metadata_error(
    runtime, monkeypatch, capsys
):
    import check_release_consistency as checks
    import sys

    def missing_index(data):
        raise ValueError("APT-Testindex fehlt")

    monkeypatch.setattr(runtime, "check_updates", missing_index)
    monkeypatch.setattr(sys, "argv", ["check_release_consistency.py"])
    monkeypatch.setenv("NETMON_RELEASE_COMMIT", "b" * 40)
    assert checks.main() == 1
    assert "APT-Testindex fehlt" in capsys.readouterr().out
    monkeypatch.delenv("NETMON_RELEASE_COMMIT")
    checks.main()
    assert "APT-Testindex fehlt" not in capsys.readouterr().out


def test_release_tracks_inventory_and_checker(runtime):
    import netmon_release_source as source

    assert {
        runtime.MANIFEST,
        "scripts/netmon_reader_runtime.py",
        "packaging/component-sources.json",
    } <= set(source.RELEASE_INPUTS)
    assert (
        "NETMON_RELEASE_COMMIT"
        in (ROOT / "scripts/netmon_release_common.sh").read_text()
    )


@pytest.mark.parametrize(
    "line",
    ["liba:amd64, libb:amd64: /usr/lib/foo", "", "diversion by app from: /usr/lib/foo"],
)
def test_missing_or_ambiguous_package_owners_fail(runtime, monkeypatch, line):
    monkeypatch.setattr(runtime, "query", lambda *_: line)
    with pytest.raises(ValueError, match="Paketzuordnung"):
        runtime.package_owners({"/usr/lib/foo"})


def test_native_inventory_rejects_linked_ancestor(runtime, tmp_path):
    target = tmp_path / "real" / "_internal"
    target.mkdir(parents=True)
    (tmp_path / "reader").symlink_to(target.parent)
    with pytest.raises(ValueError, match="verlinkt"):
        runtime.native_files(tmp_path / "reader" / "_internal")
