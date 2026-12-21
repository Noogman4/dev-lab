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
import sys
from tempfile import TemporaryDirectory

from build_netmon_browser_runtime_deb import BUNDLED_ESR, extract_runtime
from netmon_appstream import stage_catalog
from read_netmon_version import (
    ROOT,
    is_prerelease,
    is_release_version,
    read_netmon_version,
)

SUITE_SOURCE = "site/packages/netmonroots-suite17-amd64.deb"
SUITE_VERSION = "1.1.22~beta4+projectm1+suite17"
SUITE_APP_VERSION = "1.1.22~beta4"
RUNTIME_UPDATES = (
    "core/projectm_frontend.py",
    "core/projectm_import_plan.py",
    "core/projectm_pack_files.py",
    "core/user_backup.py",
    "features/web_browser_downloads.py",
    "features/web_browser_updates.py",
    "lang/de.json",
    "lang/en.json",
    "modules/secure_browser/browser_audio.py",
    "modules/secure_browser/session.py",
    "netmon_projectm_sidecar.py",
    "netmon_radio_app.py",
    "netmon_radio_core.py",
    "ui/radio_preset_progress.py",
    "ui/tabs/settings_browser.py",
    "ui/tabs/settings_tab.py",
)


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
    write_gzip(stage / "usr/share/man/man1/netmon.1.gz", ROOT / "packaging/netmon.1")


def stage_desktop_catalog(stage):
    share = stage / "usr/share"
    metainfo = share / "metainfo/com.netmonroots.NetMon.metainfo.xml"
    legacy = metainfo.with_name("netmon.metainfo.xml")
    if legacy.is_file():
        legacy.rename(metainfo)
    stage_catalog(share, metainfo, "netmon", "netmon")


def stage_runtime_updates(stage):
    source = ROOT / "netmon"
    runtime = stage / "usr/lib/netmon/netmon"
    for relative in RUNTIME_UPDATES:
        target = runtime / relative
        shutil.copyfile(source / relative, target)
        target.chmod(0o644)

    # Keep the pinned suite's additional browser network and USB protections.
    for patch in ("suite17-browser-playback.patch", "suite17-browser-settings.patch"):
        subprocess.run(
            [
                "patch",
                "--batch",
                "--forward",
                "--fuzz=0",
                "-p1",
                "-i",
                str(ROOT / "packaging/stable" / patch),
            ],
            cwd=stage,
            check=True,
        )

    firefox = stage / "opt/netmon-web-browser/firefox"
    with TemporaryDirectory(prefix="verified-esr-", dir=stage.parent) as directory:
        updated = extract_runtime(
            ROOT / "dist/netmon-firefox-esr" / BUNDLED_ESR,
            BUNDLED_ESR,
            Path(directory),
        )
        shutil.rmtree(firefox)
        updated.rename(firefox)

    # Both renderers must use the same preset limits as the committed frontend.
    builder = ROOT / "scripts/build_projectm_pcm.py"
    for flags in ([], ["--gpu"]):
        subprocess.run([sys.executable, "-I", str(builder), *flags], check=True)
    native = "native/projectm_pcm"
    for relative in (
        "pcm_renderer.cpp",
        "build/build.json",
        "build/egl-build.json",
        "build/pcm-renderer",
        "build/egl-renderer",
    ):
        target = runtime / native / relative
        shutil.copyfile(source / native / relative, target)
        target.chmod(0o755 if relative.endswith("-renderer") else 0o644)


def update_control(stage, version, previous_version=SUITE_VERSION):
    control = stage / "DEBIAN/control"
    new, count = re.subn(
        rf"^Version: {re.escape(previous_version)}$",
        f"Version: {version}",
        control.read_text(),
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("DEB-Version ist nicht eindeutig")
    new = re.sub(
        r"(?m)^(Provides|Replaces): .+$",
        lambda line: re.sub(
            r"netmon-web-browser-runtime \(= [^)]+\)",
            f"netmon-web-browser-runtime "
            f"({'=' if line[1] == 'Provides' else '<='} {BUNDLED_ESR}+netmon1)",
            line[0],
        ),
        new,
    )
    total = 0
    checksums = []
    for path in sorted(stage.rglob("*")):
        if path.is_relative_to(control.parent):
            continue
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            continue
        if stat.S_IMODE(info.st_mode) not in {0o644, 0o755}:
            raise ValueError(f"Unerwartete Paketdateirechte: {path.relative_to(stage)}")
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
        stage_runtime_updates(stage)
        stage_release_files(stage, version)
        stage_desktop_catalog(stage)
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
