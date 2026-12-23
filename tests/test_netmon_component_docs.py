"""Documentation must follow the exact component used by each package."""

from pathlib import Path
import subprocess

import pytest

from tests.test_netmon_qt_runtime import write_qt_fixture


@pytest.fixture
def builders(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import build_netmon_standalone_download_debs as standalone
    import promote_netmon_suite_deb as suite

    return standalone, suite


@pytest.mark.parametrize(
    "package,missing",
    [
        ("netmon-secure-browser", "copyright"),
        ("netmon-secure-browser", "copyright.original"),
        ("netmon-linux-reader", "README.md"),
        ("netmon-linux-reader", "LICENSE"),
        ("netmon-linux-reader", "copyright"),
    ],
)
def test_incomplete_component_docs_stop_build(builders, tmp_path, package, missing):
    standalone, _ = builders
    docs = tmp_path / "usr/share/doc" / package
    docs.mkdir(parents=True)
    for name in standalone.REQUIRED_DOCS[package]:
        if name != missing:
            (docs / name).write_text(name)
    with pytest.raises(ValueError, match=missing):
        standalone.component_docs(tmp_path, package)
    (docs / missing).touch()
    with pytest.raises(ValueError, match=missing):
        standalone.component_docs(tmp_path, package)


def test_suite_replaces_stale_docs_from_pinned_debs(builders, tmp_path, monkeypatch):
    standalone, suite = builders
    monkeypatch.setattr(suite, "ROOT", tmp_path)
    stage = tmp_path / "suite"
    (stage / "usr/bin").mkdir(parents=True)
    (tmp_path / suite.COMPONENT_DIR).mkdir(parents=True)
    (tmp_path / "packaging").mkdir()
    expected = {}
    pins = []
    for filename, package, launcher, runtime, _ in suite.PACKAGES:
        source = tmp_path / package
        (source / "DEBIAN").mkdir(parents=True)
        (source / "DEBIAN/control").write_text(
            f"Package: {package}\nVersion: 1.0\nArchitecture: amd64\n"
            "Maintainer: Test <test@example.org>\nDescription: Test\n"
        )
        (source / "usr/bin").mkdir(parents=True)
        (source / "usr/bin" / launcher).write_text("launcher")
        (stage / runtime).mkdir(parents=True)
        write_qt_fixture(source / runtime, "6.12.1")
        if package == "netmon-secure-browser":
            resources = (
                source
                / runtime
                / ("runtime/lib/python3.12/site-packages/secure_browser/resources")
            )
            resources.mkdir(parents=True)
        relative = Path("usr/share/doc") / package
        (stage / relative).mkdir(parents=True)
        (stage / relative / "stale").write_text("Suite 17")
        (source / relative).mkdir(parents=True)
        for name in (*standalone.REQUIRED_DOCS[package], "extra-notice"):
            data = f"{package}/{name}".encode()
            (source / relative / name).write_bytes(data)
            expected[relative / name] = data
        deb = tmp_path / suite.COMPONENT_DIR / filename
        subprocess.run(["dpkg-deb", "--build", source, deb], check=True)
        pins.append(f"{suite.digest(deb)}  {deb.relative_to(tmp_path)}")
    (tmp_path / "packaging/release-assets.sha256").write_text("\n".join(pins))
    suite.stage_components(stage)
    assert {
        path.relative_to(stage): path.read_bytes()
        for path in (stage / "usr/share/doc").glob("*/*")
    } == expected


def test_current_container_example_replaces_suite_template(builders, tmp_path):
    _, suite = builders
    tools = tmp_path / "usr/lib/netmon"
    example = tools / suite.CONTAINER_EXAMPLE
    example.parent.mkdir(parents=True)
    example.write_text("stale")
    suite.stage_browser_tools(tmp_path)
    assert example.read_bytes() == (suite.ROOT / suite.CONTAINER_EXAMPLE).read_bytes()
    assert example.stat().st_mode & 0o777 == 0o644
    assert (tools / suite.CONTAINER_BUILDER).stat().st_mode & 0o777 == 0o755


@pytest.mark.parametrize(
    "filename,package",
    [
        ("secure-browser-amd64.deb", "netmon-secure-browser"),
        ("linux-command-reader-amd64.deb", "netmon-linux-reader"),
    ],
)
def test_standalone_preserves_pinned_documentation(
    builders, tmp_path, filename, package
):
    standalone, _ = builders
    pins = (
        (standalone.ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    )
    packages = dict(
        (path, sha)
        for sha, path in (
            line.split("  ") for line in pins if line.endswith("/" + filename)
        )
    )
    assert len(packages) == 2
    if not any((standalone.ROOT / path).exists() for path in packages):
        pytest.skip("Separate release inputs unavailable")
    expected = {}
    for path, sha in packages.items():
        deb = standalone.ROOT / path
        assert standalone.digest(deb) == sha
        suffix = "-standalone" if path.startswith("dist/standalone-system/") else ""
        name = package + suffix
        target = tmp_path / name
        subprocess.run(["dpkg-deb", "--extract", deb, target], check=True)
        docs = target / "usr/share/doc" / name
        expected[suffix] = {
            p.name: p.read_bytes() for p in docs.iterdir() if p.is_file()
        }
    original = expected[""]
    if package == "netmon-secure-browser":
        assert original["copyright.original"].startswith(b"MIT License")
        original.setdefault("LICENSE", original["copyright"])
    assert expected["-standalone"] == original
