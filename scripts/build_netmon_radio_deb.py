#!/usr/bin/env python3
"""Build a standalone amd64 radio from checked NetMonRoots release assets."""

import argparse
import ast
import hashlib
from importlib.util import resolve_name
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from netmon.core.projectm_archive import (  # noqa: E402
    check_zip_envelope,
    validate_members,
)
from netmon.core.projectm_import_plan import ImportPlan  # noqa: E402
from netmon.core.projectm_zip import ASSET_EXTENSIONS, PRESET_EXTENSIONS  # noqa: E402
from netmon.core.projectm_native import LIBRARY_SHA256  # noqa: E402

VERSION = "1.1.22+radio2"
NAME = "netmon-radio"
SUITE = (
    "dist/netmon_1.1.22_amd64.deb",
    "da0ef2caf3efc7710f5df0d1f02a7d11c06482b7455ec4b75e817be74fae6fe5",
)
READER = (
    "site/packages/linux-command-reader-amd64.deb",
    "f3f53ddb53728fc03428e6a525f559e40f1aaa3d01dae5a4c42a2fe58e4c5975",
)
MILKDROP = (
    "dist/MilkDrop-Zufallsauswahl-100MB.zip",
    "f0f0554b623913564aefb6bdbce16772d42af2700373ffd9f119d48158a88c32",
)
FLATPAK = Path("/var/lib/flatpak/app/net.sourceforge.projectM/current/active/files")
PROJECTM_FILES = (
    ("lib/libprojectM.so.3", LIBRARY_SHA256),
    (
        "manifest.json",
        "4bbe3b0e7bca805c1dc4e7ddbc35258ef0e40d01aa6ef69c0e54224f1bab052a",
    ),
    (
        "share/projectM/fonts/Vera.ttf",
        "c4c45690b345435b2cba52ecabe275f05e49b389b39fe68ad03afbb551288d3d",
    ),
    (
        "share/projectM/fonts/VeraMono.ttf",
        "da4281dc7db17a3dfce64a62ced92875c5895340055ec8ba24a3914eb97b349d",
    ),
    (
        "share/licenses/net.sourceforge.projectM/projectm/LICENSE.txt",
        "0fecfb1582cb164c14e948a4f28447689b3fbf2866d03c09a353c9c5fc93610d",
    ),
)
UPDATES = (
    "netmon/core/projectm_frontend.py",
    "netmon/core/projectm_gpu.py",
    "netmon/core/radio_recording_catalog.py",
    "netmon/features/radio_controller.py",
    "netmon/lang/de.json",
    "netmon/lang/en.json",
    "netmon/netmon_projectm_sidecar.py",
    "netmon/netmon_radio_app.py",
    "netmon/ui/radio_recording_search.py",
)
WORKERS = (
    "core.projectm_frontend_worker",
    "core.projectm_display_worker",
    "core.projectm_pcm_worker",
    "core.projectm_pixel_worker",
    "core.radio_catalog",
    "core.radio_fetch",
    "core.radio_pcm",
    "core.radio_svg",
)
LAUNCHER = """#!/bin/sh
set -eu
runtime=$(CDPATH='' cd -- "${0%/*}/../lib/netmon-radio" && pwd -P)
exec /usr/bin/python3 -B -E -s "$runtime/netmon_radio_app.py" "$@"
"""
DESKTOP = """[Desktop Entry]
Type=Application
Name=NetMon Radio
Comment=Internetradio, Aufnahmen und MilkDrop-Visualisierungen
Comment[en]=Internet radio, recordings and MilkDrop visualisations
Exec=/usr/bin/netmon-radio
TryExec=/usr/bin/netmon-radio
Icon=netmon-radio-standalone
Terminal=false
StartupWMClass=NetMonRadio
Categories=AudioVideo;Audio;Player;
"""
DEPENDENCIES = (
    "python3 (>= 3.11)",
    "python3-tk",
    "python3-pil",
    "python3-pil.imagetk",
    "mpv",
    "ffmpeg",
    "bubblewrap (>= 0.9.0)",
    "slirp4netns (>= 1.2.1)",
    "systemd",
    "util-linux",
    "ca-certificates",
    "xvfb",
    "xauth",
    "x11-xkb-utils",
    "libc6 (>= 2.34)",
    "libstdc++6",
    "libgcc-s1",
    "libgl1",
    "libegl1",
    "libegl-mesa0",
    "libgl1-mesa-dri",
    "libx11-6",
    "libqt5gui5t64 | libqt5gui5",
    "libqt5opengl5t64 | libqt5opengl5",
    "fontconfig",
    "pulseaudio-utils",
)


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verified(path, digest):
    if not path.is_file() or sha256(path) != digest:
        raise ValueError(f"Unpassender Build-Eingang: {path}")
    return path


def extract_deb(deb, destination, selected):
    with subprocess.Popen(
        ["dpkg-deb", "--fsys-tarfile", str(deb)], stdout=subprocess.PIPE
    ) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            for member in archive:
                if selected(member.name.removeprefix("./")):
                    archive.extract(member, destination, filter="data")
        if proc.wait():
            raise ValueError(f"DEB konnte nicht gelesen werden: {deb.name}")


def required_modules(source):
    pending = {"netmon.netmon_radio_app"}
    pending.update("netmon." + worker for worker in WORKERS)
    visited, files = set(), set()
    while pending:
        module = pending.pop()
        if module in visited or module.split(".")[0] != "netmon":
            continue
        visited.add(module)
        path = source.joinpath(*module.split("."))
        package = path.is_dir()
        path = path / "__init__.py" if package else path.with_suffix(".py")
        if not path.is_file():
            continue
        files.add(path.relative_to(source))
        parent = module.rpartition(".")[0]
        if parent:
            pending.add(parent)
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                pending.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    base = resolve_name(
                        "." * node.level + base, module if package else parent
                    )
                pending.add(base)
                pending.update(
                    f"{base}.{alias.name}" for alias in node.names if alias.name != "*"
                )
    return files


def copy(source, destination, mode=0o644):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    destination.chmod(mode)


def write(destination, content, mode=0o644):
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")
    destination.chmod(mode)


def stage_presets(destination):
    with verified(ROOT / MILKDROP[0], MILKDROP[1]).open("rb") as stream:
        size, count = check_zip_envelope(stream)
        with zipfile.ZipFile(stream) as archive:
            entries = validate_members(archive, size, count)
            if sum(member.file_size for member, _ in entries) > 100_000_000:
                raise ValueError("MilkDrop-Sammlung überschreitet 100 MB")
            plan = ImportPlan(
                entries, PRESET_EXTENSIONS, PRESET_EXTENSIONS | ASSET_EXTENSIONS
            )
            if len(plan.files) != count:
                raise ValueError("Unerwartete Dateien in der MilkDrop-Sammlung")
            for item in plan.files:
                path = destination.joinpath(*item.parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item.member) as source, path.open("xb") as target:
                    shutil.copyfileobj(source, target)
                path.chmod(0o644)


def stage_inputs(work, stage, projectm):
    suite = verified(ROOT / SUITE[0], SUITE[1])
    reader = verified(ROOT / READER[0], READER[1])
    extract_deb(
        suite,
        work,
        lambda name: name.startswith(("usr/lib/netmon/", "usr/share/doc/netmon/")),
    )
    source = work / "usr/lib/netmon"
    runtime = stage / "usr/lib/netmon-radio"
    for relative in required_modules(source):
        copy(source / relative, runtime / relative)
    for relative in UPDATES:
        copy(ROOT / relative, runtime / relative)
    for relative in (
        "netmon/config/radio_stations.json",
        "netmon/config/radio_favorites.json",
        "netmon/config/radio_settings.json",
        "tools/netmon-radio.png",
    ):
        copy(source / relative, runtime / relative)
    native = "netmon/native/projectm_pcm"
    shutil.copytree(source / native, runtime / native)
    copy(ROOT / "packaging/radio/launcher.py", runtime / "netmon_radio_app.py")
    asset_root = runtime / "radio-assets"
    intro = "opt/netmon-linux-reader/_internal/netmon_linux_reader/data/netmonroots-startup.gif"
    extract_deb(reader, work, lambda name: name == intro)
    copy(work / intro, asset_root / "netmonroots-startup.gif")
    for filename, digest in PROJECTM_FILES:
        copy(verified(projectm / filename, digest), asset_root / "projectm" / filename)
    stage_presets(asset_root / "milkdrop")
    write(stage / "usr/bin/netmon-radio", LAUNCHER, mode=0o755)
    write(stage / "usr/share/applications/netmon-radio-standalone.desktop", DESKTOP)
    metainfo = "com.netmonroots.Radio.metainfo.xml"
    copy(ROOT / "packaging/radio" / metainfo, stage / "usr/share/metainfo" / metainfo)
    copy(
        source / "tools/netmon-radio.png",
        stage / "usr/share/pixmaps/netmon-radio-standalone.png",
    )
    docs = stage / "usr/share/doc/netmon-radio"
    copy(work / "usr/share/doc/netmon/copyright", docs / "copyright")
    copy(ROOT / "packaging/radio/README.Debian", docs / "README.Debian")


def write_control(stage):
    checksums = []
    installed_bytes = 0
    for path in sorted(stage.rglob("*")):
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            continue
        installed_bytes += info.st_size
        with path.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "md5").hexdigest()
        checksums.append(f"{checksum}  {path.relative_to(stage)}\n")
    control = (
        f"Package: {NAME}\nVersion: {VERSION}\nArchitecture: amd64\n"
        "Section: sound\nPriority: optional\n"
        "Maintainer: NetMonRoots <support@netmonroots.com>\n"
        f"Installed-Size: {(installed_bytes + 1023) // 1024}\n"
        f"Depends: {', '.join(DEPENDENCIES)}\n"
        "Description: NetMon Radio with MilkDrop visualisations\n"
        " Standalone Tk radio with favourites, local media, recording and\n"
        " protected projectM visualisation, including a MilkDrop starter selection.\n"
    )
    write(stage / "DEBIAN/control", control)
    write(stage / "DEBIAN/md5sums", "".join(checksums))


def build(output, projectm):
    output = output.absolute()
    if os.path.lexists(output):
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="netmon-radio-") as temp:
        work = Path(temp)
        stage = work / "pkg"
        stage_inputs(work, stage, projectm)
        write_control(stage)
        for directory in [stage, *[path for path in stage.rglob("*") if path.is_dir()]]:
            directory.chmod(0o755)
        finished = work / output.name
        subprocess.run(
            [
                "dpkg-deb",
                "--root-owner-group",
                "--threads-max=2",
                "--build",
                str(stage),
                str(finished),
            ],
            check=True,
        )
        with finished.open("rb") as source, output.open("xb") as destination:
            shutil.copyfileobj(source, destination)
        output.chmod(0o644)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / f"dist/{NAME}_{VERSION}_amd64.deb"
    )
    parser.add_argument("--projectm-payload", type=Path, default=FLATPAK)
    args = parser.parse_args()
    print(build(args.output, args.projectm_payload))


if __name__ == "__main__":
    main()
