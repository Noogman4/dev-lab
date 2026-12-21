from pathlib import Path

import pytest


@pytest.fixture
def tooling(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import build_netmon_browser_apt as repository
    import prepare_netmon_browser_esr as preparation

    return preparation, repository


def test_preparation_does_not_rebuild_published_or_older_version(
    tmp_path, monkeypatch, tooling
):
    preparation, _ = tooling
    monkeypatch.setattr(preparation, "BUNDLED_ESR", "153.9.0esr")
    monkeypatch.setattr(preparation, "latest_esr_release", lambda: "153.9.0esr")
    assert preparation.prepare(tmp_path, published_version="153.9.0esr") is None
    with pytest.raises(ValueError, match="ältere Version"):
        preparation.prepare(tmp_path, published_version="153.10.0esr")
    assert not list(tmp_path.iterdir())


def test_preparation_reuses_intact_candidate_and_rejects_changed_bytes(
    tmp_path, monkeypatch, tooling
):
    preparation, _ = tooling
    version = "153.9.0esr"
    monkeypatch.setattr(preparation, "BUNDLED_ESR", version)
    monkeypatch.setattr(preparation, "latest_esr_release", lambda: version)
    builds = []

    def build(source, version, package):
        builds.append((source, version))
        package.write_bytes(b"test package")
        return package

    monkeypatch.setattr(preparation, "build", build)
    source = tmp_path / "source"
    output = tmp_path / "candidates"
    candidate = preparation.prepare(output, source=source)
    assert preparation.prepare(output, source=source) == candidate
    assert builds == [(source, version)]
    package = next(candidate.glob("*.deb"))
    package.write_bytes(b"changed")
    with pytest.raises(ValueError, match="inkonsistent"):
        preparation.prepare(output, source=source)


def test_repository_rejects_unreviewed_bytes_before_signing(
    tmp_path, monkeypatch, tooling
):
    _, repository = tooling
    package = tmp_path / "candidate.deb"
    package.write_bytes(b"unreviewed data")
    monkeypatch.setattr(
        repository,
        "_package_version",
        lambda *_args: pytest.fail("unreviewed package inspected"),
    )
    with pytest.raises(ValueError, match="freigegebenen SHA-256"):
        repository.build_repository(
            package,
            tmp_path / "repository",
            sha256="0" * 64,
            gpg_home=tmp_path,
            fingerprint="A" * 40,
        )
    assert not (tmp_path / "repository").exists()


@pytest.mark.parametrize(
    "name, architecture", [("netmon", "amd64"), ("netmon-web-browser-esr", "arm64")]
)
def test_repository_accepts_only_the_dedicated_amd64_runtime(
    tmp_path, monkeypatch, tooling, name, architecture
):
    _, repository = tooling
    monkeypatch.setattr(
        repository.subprocess,
        "check_output",
        lambda *_args, **_kwargs: (
            f"Package: {name}\nArchitecture: {architecture}\nVersion: 153.9.0esr+netmon1\n"
        ),
    )
    with pytest.raises(ValueError, match="Nur amd64-Pakete"):
        repository._package_version(tmp_path / "candidate.deb")
