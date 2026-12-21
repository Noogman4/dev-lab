#!/usr/bin/env python3
"""Build a separately installable NetMon browser ESR runtime from Mozilla files."""

import argparse
import hashlib
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from netmon.core import firefox_runtime  # noqa: E402

BUNDLED_ESR = "153.9.0esr"
RUNTIME_SOURCE = ROOT / "dist/netmon-firefox-esr"
UPDATE_PATH = "opt/netmon-web-browser-esr/firefox"
PACKAGE = "netmon-web-browser-esr"


def _mozilla_member(member, destination):
    path = Path(member.name)
    if path.parts[:1] != ("firefox",) or not (member.isdir() or member.isfile()):
        raise ValueError(f"Unerwarteter Eintrag im Firefox-Archiv: {member.name}")
    return tarfile.data_filter(member, destination)


def extract_runtime(source, version, destination):
    """Verify the Mozilla signature and extract the same authenticated archive."""
    if re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?esr", version) is None:
        raise ValueError("Eine eindeutige Firefox-ESR-Version wird benötigt.")
    if not destination.is_dir() or any(destination.iterdir()):
        raise ValueError("Firefox benötigt ein leeres Build-Verzeichnis.")
    archive_name = f"firefox-{version}.tar.xz"
    with TemporaryDirectory(prefix="mozilla-manifest-") as directory:
        manifest_dir = Path(directory)
        for name, limit in (
            ("SHA256SUMS", firefox_runtime.MAX_MANIFEST_BYTES),
            ("SHA256SUMS.asc", firefox_runtime.MAX_SIGNATURE_BYTES),
        ):
            with (source / name).open("rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError(f"Mozilla-Datei ist zu groß: {name}")
            (manifest_dir / name).write_bytes(data)
        firefox_runtime._verify_manifest(manifest_dir, "/usr/bin/gpgv")
        expected = firefox_runtime._manifest_digest(
            manifest_dir / "SHA256SUMS", f"linux-x86_64/en-US/{archive_name}"
        )
    with (source / archive_name).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(
                "Firefox-Archiv stimmt nicht mit der Mozilla-Signatur überein."
            )
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:xz") as archive:
            archive.extractall(destination, filter=_mozilla_member)
    runtime = destination / "firefox"
    for path in runtime.rglob("*"):
        # Debian payloads need to be readable by users other than the builder.
        path.chmod(0o755 if path.stat().st_mode & 0o111 else 0o644)
    runtime.chmod(0o755)
    if not all(
        (runtime / name).stat().st_mode & 0o111 for name in ("firefox", "firefox-bin")
    ):
        raise ValueError("Firefox und firefox-bin müssen ausführbar sein.")
    return runtime


def build(source, version, output):
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(
        prefix="netmon-browser-esr-", dir=output.parent
    ) as directory:
        work = Path(directory)
        stage = work / "package"
        runtime = stage / UPDATE_PATH
        runtime.parent.mkdir(parents=True)
        for directory in (stage, stage / "opt", runtime.parent):
            directory.chmod(0o755)
        extract_runtime(source, version, runtime.parent)
        control = stage / "DEBIAN"
        control.mkdir()
        control.chmod(0o755)
        checksums = []
        size = 0
        for path in sorted(runtime.rglob("*")):
            if path.is_file():
                size += path.stat().st_size
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "md5").hexdigest()
                checksums.append(f"{digest}  {path.relative_to(stage)}\n")
        (control / "md5sums").write_text("".join(checksums), encoding="utf-8")
        (control / "control").write_text(
            f"Package: {PACKAGE}\n"
            f"Version: {version}+netmon1\n"
            "Architecture: amd64\n"
            "Section: web\n"
            "Priority: optional\n"
            f"Installed-Size: {(size + 1023) // 1024}\n"
            "Maintainer: Mr. Happy <netmon.proglab@protonmail.ch>\n"
            "Depends: libgtk-3-0t64 | libgtk-3-0, libasound2t64 | libasound2, "
            "libdbus-1-3, libx11-xcb1, libstdc++6, fontconfig, fonts-dejavu-core, ca-certificates\n"
            "Description: Firefox ESR update for the NetMonRoots Browser\n"
            " Provides an administrator-managed Firefox runtime for NetMon.\n",
            encoding="utf-8",
        )
        for path in control.iterdir():
            path.chmod(0o644)
        result = work / output.name
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", str(stage), str(result)],
            check=True,
        )
        output.hardlink_to(result)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="Mozilla release name, for example 153.9.0esr")
    parser.add_argument(
        "--source", type=Path, help="directory with the archive and signed SHA256SUMS"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(
        build(args.source or RUNTIME_SOURCE / args.version, args.version, args.output)
    )
