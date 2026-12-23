"""Packaging checks use inert files. No package Python or Qt code is imported."""

import hashlib
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
BROWSER = "netmon-secure-browser"
READER = "netmon-linux-reader"


@pytest.fixture
def qt(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import netmon_qt_runtime

    return netmon_qt_runtime


def write_qt_fixture(runtime, version):
    reader = runtime.name.startswith(READER)
    site = runtime / ("_internal" if reader else "runtime/lib/python3.12/site-packages")
    libs = site if reader else site / "PySide6/Qt/lib"
    abi = version.rsplit(".", 1)[0]
    for lib in (
        site / "PySide6/QtCore.abi3.so",
        (site if reader else site / "PySide6") / f"libpyside6.abi3.so.{abi}",
        (site if reader else site / "shiboken6") / f"libshiboken6.abi3.so.{abi}",
    ):
        lib.parent.mkdir(parents=True, exist_ok=True)
        lib.write_bytes(b"\x7fELF")
    libs.mkdir(parents=True, exist_ok=True)
    core = libs / "libQt6Core.so.6"
    core.write_bytes(f"\x7fELF\0Qt {version} (x86_64-test)\0{version}\0".encode())
    for name in (["PySide6"] if reader else []) + ["PySide6_Essentials", "shiboken6"]:
        meta = site / f"{name.lower()}-{version}.dist-info/METADATA"
        meta.parent.mkdir()
        meta.write_text(f"Name: {name}\nVersion: {version}\n")
    return site, core


@pytest.mark.parametrize(
    "name,version",
    [
        (BROWSER, "6.11.3"),
        (BROWSER, "6.11.10"),
        (BROWSER, "6.12.1"),
        (READER, "6.12.1"),
        (READER, "6.12.10"),
    ],
)
def test_minimum_and_newer_qt(qt, tmp_path, name, version):
    write_qt_fixture(tmp_path / qt.RUNTIMES[name][0], version)
    assert qt.check_qt_runtime(tmp_path, name) == version


@pytest.mark.parametrize(
    "name,version",
    [
        (BROWSER, "6.11.2"),
        (BROWSER, "6.12.0"),
        (READER, "6.11.3"),
        (READER, "6.12.0"),
        (READER, "7.0.0"),
    ],
)
def test_disallowed_qt(qt, tmp_path, name, version):
    write_qt_fixture(tmp_path / qt.RUNTIMES[name][0], version)
    with pytest.raises(ValueError, match="unzulässig"):
        qt.check_qt_runtime(tmp_path, name)


@pytest.mark.parametrize("name", ["pyside6", "pyside6_essentials", "shiboken6"])
@pytest.mark.parametrize("problem", ["old", "missing", "duplicate", "link"])
def test_metadata_must_match_qt(qt, tmp_path, name, problem):
    site, _ = write_qt_fixture(tmp_path / qt.RUNTIMES[READER][0], "6.12.1")
    path = site / f"{name}-6.12.1.dist-info/METADATA"
    if problem == "old":
        path.write_text(f"Name: {name}\nVersion: 6.12.0\n")
    elif problem == "duplicate":
        (site / f"{name}-6.12.0.dist-info").mkdir()
    else:
        original = path.rename(tmp_path / "backup")
        if problem == "link":
            path.symlink_to(original)
    with pytest.raises(ValueError, match="Qt"):
        qt.check_qt_runtime(tmp_path, READER)


@pytest.mark.parametrize(
    "problem", ["missing", "link", "multiple", "ambiguous", "malformed", "binding"]
)
def test_broken_runtime_is_rejected(qt, tmp_path, problem):
    site, core = write_qt_fixture(tmp_path / qt.RUNTIMES[BROWSER][0], "6.11.3")
    if problem in {"link", "missing"}:
        old = core.rename(tmp_path / "other")
        if problem == "link":
            core.symlink_to(old)
    elif problem == "multiple":
        (site / core.name).write_bytes(core.read_bytes())
    elif problem == "ambiguous":
        core.write_bytes(core.read_bytes() + b"\0Qt 6.11.2 (x86_64-old)\0")
    elif problem == "binding":
        (site / "PySide6/QtCore.abi3.so").write_bytes(b"")
    else:
        core.write_bytes(b"\x7fELF\0Qt 6.11.3\0")
    with pytest.raises(ValueError, match="Qt"):
        qt.check_qt_runtime(tmp_path, BROWSER)


def build_fixture(source, deb, name, version="1"):
    control = source / "DEBIAN/control"
    control.parent.mkdir()
    control.write_text(
        f"Package: {name}\nVersion: {version}\nArchitecture: amd64\n"
        "Maintainer: Test <test@example.org>\nDescription: Fixture\n"
    )
    subprocess.run(["dpkg-deb", "--build", source, deb], check=True)


def build_suite_fixture(source, deb, version, browser="6.11.3", reader="6.12.1"):
    write_qt_fixture(source / "usr/lib/netmon-secure-browser", browser)
    write_qt_fixture(source / "opt/netmon-linux-reader", reader)
    build_fixture(source, deb, "netmon", version)


@pytest.mark.parametrize("directory", ["dist", "site/dist"])
@pytest.mark.parametrize("component,old", [("browser", "6.11.2"), ("reader", "6.12.0")])
def test_prebuilt_download_checks_both_runtimes(
    qt, tmp_path, monkeypatch, directory, component, old
):
    import check_release_consistency as checks

    monkeypatch.setattr(checks, "ROOT", tmp_path)
    deb = tmp_path / directory / "netmon_1.1.27_amd64.deb"
    deb.parent.mkdir(parents=True)
    build_suite_fixture(tmp_path / "tree", deb, "1.1.27", **{component: old})
    with pytest.raises(ValueError, match=f"Qt {old} unzulässig"):
        checks.check_download_verification(deb.name, "test")


def test_beta_download_rejects_pinned_old_suite(qt, tmp_path, monkeypatch):
    import check_release_consistency as checks

    monkeypatch.setattr(checks, "ROOT", tmp_path)
    beta = {
        "version": "1.1.27~beta1",
        "package_version": "1.1.27~beta1+projectm1+suite18",
    }
    deb = tmp_path / "site/packages/netmonroots-suite18-amd64.deb"
    deb.parent.mkdir(parents=True)
    build_suite_fixture(
        tmp_path / "tree", deb, beta["package_version"], reader="6.12.0"
    )
    digest = hashlib.sha256(deb.read_bytes()).hexdigest()
    (deb.parent / "SHA256SUMS").write_text(f"{digest}  {deb.name}\n")
    (tmp_path / "packaging").mkdir()
    (tmp_path / "packaging/release-assets.sha256").write_text(
        f"{digest}  site/packages/{deb.name}\n"
    )
    with pytest.raises(ValueError, match="Qt 6.12.0 unzulässig"):
        checks.check_suite_package(beta, "")


@pytest.mark.parametrize("kind", ["site", "update"])
def test_primary_suite_checked_before_manifest(qt, tmp_path, monkeypatch, kind):
    import verify_netmon_release_bundle as verifier

    latest = {"version": "1.1.27", "package_architecture": "amd64"}
    monkeypatch.setattr(verifier, "website_metadata", lambda: latest)
    monkeypatch.setattr(verifier, "read_netmon_version", lambda: latest["version"])
    # No standalone downloads are needed for this primary payload test.
    monkeypatch.setattr(verifier, "check_channel_payloads", lambda *_: None)
    public = tmp_path / "public_html"
    _, package, required, _, _ = verifier.release_layout(kind)
    for name in required - verifier.MANIFEST_FILES:
        (public / name).parent.mkdir(parents=True, exist_ok=True)
        (public / name).touch()
    deb = public / "dist" / package
    build_suite_fixture(tmp_path / "tree", deb, latest["version"], browser="6.11.2")
    digest = hashlib.sha256(deb.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="Qt 6.11.2 unzulässig"):
        verifier.write_manifest(public, kind, digest)
    assert not (public / verifier.RELEASE_MANIFEST).exists()


@pytest.mark.parametrize("version", ["6.12.0", "6.12.1"])
def test_finished_suite_checks_both_runtimes(qt, tmp_path, version):
    source = tmp_path / "suite"
    write_qt_fixture(source / qt.RUNTIMES[BROWSER][0], "6.11.3")
    write_qt_fixture(source / qt.RUNTIMES[READER][0], version)
    deb = tmp_path / "suite.deb"
    build_fixture(source, deb, "netmon")
    if version == "6.12.0":
        with pytest.raises(ValueError, match="6.12.0"):
            qt.check_qt_deb(deb, "netmon")
    else:
        assert qt.check_qt_deb(deb, "netmon") == {BROWSER: "6.11.3", READER: "6.12.1"}


@pytest.mark.parametrize("name,version", [(BROWSER, "6.11.2"), (READER, "6.12.0")])
def test_correctly_pinned_old_package_stops_both_builders(
    qt, tmp_path, monkeypatch, name, version
):
    import build_netmon_standalone_download_debs as standalone
    import promote_netmon_suite_deb as suite

    row = next(row for row in suite.PACKAGES if row[1] == name)
    source = tmp_path / "source"
    write_qt_fixture(source / row[3], version)
    docs = source / "usr/share/doc" / name
    docs.mkdir(parents=True)
    for filename in standalone.REQUIRED_DOCS[name]:
        (docs / filename).write_text("fixture")
    deb = tmp_path / suite.COMPONENT_DIR / row[0]
    deb.parent.mkdir(parents=True)
    build_fixture(source, deb, name)
    (tmp_path / "packaging").mkdir()
    (tmp_path / "packaging/release-assets.sha256").write_text(
        f"{suite.digest(deb)}  {deb.relative_to(tmp_path)}\n"
    )
    for module in (suite, standalone):
        monkeypatch.setattr(module, "PACKAGES", (row,))
        monkeypatch.setattr(module, "ROOT", tmp_path)
    stage = tmp_path / "stage"
    previous = stage / row[3] / "previous"
    previous.parent.mkdir(parents=True)
    previous.write_text("intact")
    with pytest.raises(ValueError, match="unzulässig"):
        suite.stage_components(stage)
    assert previous.read_text() == "intact"
    with pytest.raises(ValueError, match="unzulässig"):
        standalone.build(tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    "stem,package", [("secure-browser", BROWSER), ("linux-command-reader", READER)]
)
def test_finished_standalone_debs(qt, stem, package):
    name = f"/{stem}-amd64.deb"
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    paths = [
        ROOT / line.split("  ")[1]
        for line in pins
        if line.endswith(name) and "dist/standalone-system/" in line
    ]
    assert len(paths) == 1
    if not paths[0].exists():
        pytest.skip("Standalone release input unavailable")
    assert qt.check_qt_deb(paths[0], package + "-standalone")
