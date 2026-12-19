#!/usr/bin/env python3
"""Build the stable amd64 release from the pinned, tested Suite 17 payload."""

import argparse
import gzip
import hashlib
from pathlib import Path
import re
import shutil
import stat
import subprocess
from tempfile import TemporaryDirectory

from read_netmon_version import (
    ROOT,
    is_prerelease,
    is_release_version,
    read_netmon_version,
)

SUITE_SOURCE = "site/packages/netmonroots-suite17-amd64.deb"
SUITE_VERSION = "1.1.22~beta4+projectm1+suite17"
SUITE_APP_VERSION = "1.1.22~beta4"


def checked_source():
    source = ROOT / SUITE_SOURCE
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    if f"{digest}  {SUITE_SOURCE}" not in pins:
        raise ValueError("Suite 17 stimmt nicht mit dem gepinnten Paket überein")
    fields = subprocess.check_output(
        ["dpkg-deb", "-f", str(source), "Package", "Version", "Architecture"],
        text=True,
    ).splitlines()
    if fields != [
        "Package: netmon",
        f"Version: {SUITE_VERSION}",
        "Architecture: amd64",
    ]:
        raise ValueError("Unerwartetes Suite-17-Quellpaket")
    return source


def write_gzip(destination, source):
    destination.write_bytes(gzip.compress(source.read_bytes(), mtime=0))
    destination.chmod(0o644)


def stage_release_files(stage, version):
    app_root = stage / "usr/lib/netmon"
    constants = app_root / "netmon/config/constants.py"
    if read_netmon_version(constants) != SUITE_APP_VERSION:
        raise ValueError("Unerwartete App-Version im Suite-17-Quellpaket")
    updated, count = re.subn(
        r'^NETMON_APP_VERSION = "[^"]+"$',
        f'NETMON_APP_VERSION = "{version}"',
        constants.read_text(),
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("App-Version ist nicht eindeutig")
    constants.write_text(updated)
    guide = app_root / "docs/USER_GUIDE.md"
    shutil.copyfile(ROOT / "docs/USER_GUIDE.md", guide)
    published = stage / "usr/share/doc/netmon"
    (published / f"netmon_dokumentation_{SUITE_APP_VERSION}.html").unlink()
    for extension in ("html", "pdf"):
        name = f"netmon_dokumentation_{version}.{extension}"
        shutil.copyfile(ROOT / "dist/docs" / name, published / name)
        (published / name).chmod(0o644)
    write_gzip(published / "changelog.gz", ROOT / "packaging/changelog")
    for name in ("netmon.1", "netmon-uninstall.1"):
        write_gzip(
            stage / "usr/share/man/man1" / f"{name}.gz", ROOT / "packaging" / name
        )


def update_control(stage, version):
    control = stage / "DEBIAN/control"
    new, count = re.subn(
        rf"^Version: {re.escape(SUITE_VERSION)}$",
        f"Version: {version}",
        control.read_text(),
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("DEB-Version ist nicht eindeutig")
    total = 0
    checksums = []
    for path in sorted(stage.rglob("*")):
        if path.is_relative_to(control.parent):
            continue
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            continue
        total += info.st_size
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "md5").hexdigest()
        checksums.append(f"{digest}  {path.relative_to(stage)}\n")
    (control.parent / "md5sums").write_text("".join(checksums))
    control.write_text(
        re.sub(
            r"^Installed-Size: [0-9]+$",
            f"Installed-Size: {(total + 1023) // 1024}",
            new,
            flags=re.MULTILINE,
        )
    )


def build(output):
    version = read_netmon_version()
    if not is_release_version(version) or is_prerelease(version):
        raise ValueError("Die Suite benötigt eine Finalversion")
    if (
        output.name != f"netmon_{version}_amd64.deb"
        or output.exists()
        or output.is_symlink()
    ):
        raise ValueError("Ausgabedatei ist vorhanden oder falsch benannt")
    source = checked_source()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="netmon-final-suite-", dir=output.parent) as temp:
        stage = Path(temp) / "stage"
        subprocess.run(
            ["dpkg-deb", "--raw-extract", str(source), str(stage)], check=True
        )
        stage_release_files(stage, version)
        update_control(stage, version)
        result = Path(temp) / output.name
        subprocess.run(
            [
                "dpkg-deb",
                "--threads-max=2",
                "--root-owner-group",
                "--build",
                str(stage),
                str(result),
            ],
            check=True,
        )
        output.hardlink_to(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.output)
    print(args.output)
