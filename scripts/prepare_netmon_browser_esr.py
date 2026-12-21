#!/usr/bin/env python3
"""Prepare a verified Firefox ESR package for review."""

import argparse
import hashlib
import os
from pathlib import Path
import time
from tempfile import TemporaryDirectory

from build_netmon_browser_runtime_deb import (
    BUNDLED_ESR,
    PACKAGE,
    build,
    firefox_runtime,
)
from netmon.features.web_browser_updates import esr_version, latest_esr_release


def _download_release(version, destination):
    base = f"https://archive.mozilla.org/pub/firefox/releases/{version}/"
    archive = f"firefox-{version}.tar.xz"
    deadline = time.monotonic() + firefox_runtime.TOTAL_SECONDS
    for relative, limit in (
        ("SHA256SUMS", firefox_runtime.MAX_MANIFEST_BYTES),
        ("SHA256SUMS.asc", firefox_runtime.MAX_SIGNATURE_BYTES),
        (f"linux-x86_64/en-US/{archive}", firefox_runtime.MAX_ARCHIVE_BYTES),
    ):
        firefox_runtime.download(
            base + relative, destination / Path(relative).name, limit, deadline=deadline
        )


def _package_checksum(package):
    with package.open("rb") as stream:
        return f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {package.name}\n"


def prepare(output, *, published_version=None, source=None):
    version = latest_esr_release()
    published = esr_version(published_version) if published_version else None
    minimum = max(esr_version(BUNDLED_ESR), published or (0, 0, 0))
    if esr_version(version) < minimum:
        raise ValueError("Mozilla meldet eine ältere Version als die NetMon-Basis.")
    if published is not None and esr_version(version) == published:
        return None

    output.mkdir(parents=True, exist_ok=True)
    candidate = output / version
    name = f"{PACKAGE}_{version}+netmon1_amd64.deb"
    if os.path.lexists(candidate):
        package = candidate / name
        if (
            candidate.is_symlink()
            or package.is_symlink()
            or (
                (candidate / "SHA256SUMS").read_text(encoding="ascii")
                != _package_checksum(package)
            )
        ):
            raise ValueError(f"Vorhandenes Prüfpaket ist inkonsistent: {candidate}")
        return candidate

    with TemporaryDirectory(prefix=".esr-prepare-", dir=output) as directory:
        work = Path(directory)
        artifacts = work / "candidate"
        artifacts.mkdir()
        if source is None:
            source = work / "mozilla"
            source.mkdir()
            _download_release(version, source)
        package = build(source, version, artifacts / name)
        (artifacts / "SHA256SUMS").write_text(
            _package_checksum(package), encoding="ascii"
        )
        # A concurrent run or a failed build cannot replace a completed candidate.
        firefox_runtime._publish_no_replace(artifacts, candidate)
    return candidate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--published-version", help="last approved Mozilla ESR version")
    parser.add_argument("--source", type=Path, help="reuse local Mozilla release files")
    args = parser.parse_args()
    candidate = prepare(
        args.output, published_version=args.published_version, source=args.source
    )
    print(candidate if candidate is not None else "Kein neueres Firefox ESR.")
