#!/usr/bin/env python3
"""Sign an approved NetMon Firefox ESR package for an APT repository."""

import argparse
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import gzip
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_netmon_browser_runtime_deb import PACKAGE, firefox_runtime

SUITE = "esr"
ORIGIN = "NetMonRoots Browser ESR"


def _package_version(package):
    fields = subprocess.check_output(
        ["/usr/bin/dpkg-deb", "-f", str(package), "Package", "Architecture", "Version"],
        text=True,
    )
    match = re.fullmatch(
        rf"Package: {PACKAGE}\nArchitecture: amd64\n"
        r"Version: ([0-9]{1,4}\.[0-9]{1,4}(?:\.[0-9]{1,4})?esr\+netmon[0-9]+)\n",
        fields,
    )
    if match is None:
        raise ValueError(f"Nur amd64-Pakete von {PACKAGE} gehören in diese Quelle.")
    return match[1]


def build_repository(package, output, *, sha256, gpg_home, fingerprint, test=False):
    if not re.fullmatch(r"[a-f0-9]{64}", sha256):
        raise ValueError("Der freigegebene SHA-256-Wert muss vollständig sein.")
    if not re.fullmatch(r"[0-9A-Fa-f]{40}", fingerprint):
        raise ValueError("Der vollständige OpenPGP-Fingerabdruck ist erforderlich.")
    if os.path.lexists(output):
        raise FileExistsError(output)
    if not gpg_home.is_dir():
        raise ValueError("Das GnuPG-Verzeichnis fehlt.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(
        prefix=".netmon-browser-apt-", dir=output.parent
    ) as directory:
        stage = Path(directory) / "repository"
        pool = stage / "pool"
        pool.mkdir(parents=True)
        staged_package = pool / "candidate.deb"
        shutil.copyfile(package, staged_package)
        with staged_package.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != sha256:
                raise ValueError(
                    "Das Paket entspricht nicht dem freigegebenen SHA-256-Wert."
                )
        version = _package_version(staged_package)
        staged_package.rename(pool / f"{PACKAGE}_{version}_amd64.deb")

        distribution = stage / "dists" / SUITE
        indices = distribution / "main/binary-amd64"
        indices.mkdir(parents=True)
        packages = subprocess.check_output(
            ["/usr/bin/apt-ftparchive", "packages", "pool"], cwd=stage
        )
        (indices / "Packages").write_bytes(packages)
        (indices / "Packages.gz").write_bytes(gzip.compress(packages, mtime=0))
        origin = f"{ORIGIN} Test" if test else ORIGIN
        release_fields = {
            "Origin": origin,
            "Label": origin,
            "Suite": SUITE,
            "Codename": SUITE,
            "Architectures": "amd64",
            "Components": "main",
            "Description": "NetMonRoots Browser Firefox ESR runtime",
        }
        apt_options = [
            option
            for key, value in release_fields.items()
            for option in ("-o", f"APT::FTPArchive::Release::{key}={value}")
        ]
        release = subprocess.check_output(
            ["/usr/bin/apt-ftparchive", *apt_options, "release", f"dists/{SUITE}"],
            cwd=stage,
        )
        expiry = format_datetime(
            datetime.now(timezone.utc) + timedelta(days=45), usegmt=True
        )
        release_file = distribution / "Release"
        release_file.write_bytes(f"Valid-Until: {expiry}\n".encode("ascii") + release)
        gpg = ["/usr/bin/gpg", "--no-options", "--homedir", str(gpg_home), "--batch"]
        subprocess.run(
            [
                *gpg,
                "--local-user",
                fingerprint,
                "--output",
                str(distribution / "InRelease"),
                "--clearsign",
                str(release_file),
            ],
            check=True,
        )
        keyring = stage / "archive-keyring.gpg"
        keyring.write_bytes(subprocess.check_output([*gpg, "--export", fingerprint]))
        subprocess.run(
            [
                "/usr/bin/gpgv",
                "--homedir",
                directory,
                "--keyring",
                str(keyring),
                str(distribution / "InRelease"),
            ],
            check=True,
        )
        for path in (stage, *stage.rglob("*")):
            path.chmod(0o755 if path.is_dir() else 0o644)
        firefox_runtime._publish_no_replace(stage, output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--sha256", required=True, help="reviewed package SHA-256")
    parser.add_argument("--gpg-home", required=True, type=Path)
    parser.add_argument(
        "--fingerprint", required=True, help="explicit repository signing key"
    )
    parser.add_argument(
        "--test", action="store_true", help="use a distinct APT origin for testing"
    )
    args = parser.parse_args()
    print(
        build_repository(
            args.package,
            args.output.absolute(),
            sha256=args.sha256,
            gpg_home=args.gpg_home.absolute(),
            fingerprint=args.fingerprint,
            test=args.test,
        )
    )
