#!/usr/bin/env python3
"""Prepare independently installable website downloads from the pinned DEBs."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_netmon_secure_browser_deb import (
    install_secure_browser_icon,
    stage_profile_launcher_migration,
)
from netmon_appstream import stage_catalog
from netmon_browser_apparmor_packaging import stage_secure_browser_apparmor
from netmon_qt_runtime import check_qt_deb, check_qt_runtime
from netmon_reader_runtime import READER, load_inventory, reader_revision

ROOT = Path(__file__).resolve().parents[1]
COMPONENT_DIR = "dist/reader-candidates/0.1.0~dev0+reader.1.gfa9d650"
DOWNLOAD_DIR = "dist/standalone-system/reader-candidates/0.1.0~dev0+reader.1.gfa9d650"
STANDALONE_SUFFIX = "+standalone4"
REQUIRED_DOCS = {
    "netmon-linux-reader": ("copyright", "LICENSE", "README.md"),
    "netmon-secure-browser": ("copyright", "copyright.original"),
}
PACKAGES = (
    (
        "linux-command-reader-amd64.deb",
        "netmon-linux-reader",
        "netmon-linux-reader",
        "opt/netmon-linux-reader",
        "com.netmonroots.Reader",
    ),
    (
        "secure-browser-amd64.deb",
        "netmon-secure-browser",
        "secure-browser",
        "usr/lib/netmon-secure-browser",
        "com.netmonroots.SecureBrowser",
    ),
)
SOURCE_DATE_EPOCH = "1797638400"


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def component_docs(tree, package):
    """Require the notices shipped by the pinned component before repackaging."""
    docs = tree / "usr/share/doc" / package
    if docs.is_symlink() or not docs.is_dir():
        raise ValueError(f"Invalid documentation directory for {package}")
    for name in REQUIRED_DOCS[package]:
        path = docs / name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Invalid or missing documentation: {package}/{name}")
    return docs


def stage(source, tree, package, launcher, runtime, component):
    subprocess.run(["dpkg-deb", "--raw-extract", source, tree], check=True)
    check_qt_runtime(tree, package)
    control_dir = tree / "DEBIAN"
    if {entry.name for entry in control_dir.iterdir()} != {"control", "md5sums"}:
        raise ValueError(f"Unexpected control files in {source.name}")
    subprocess.run(["md5sum", "--quiet", "-c", "DEBIAN/md5sums"], cwd=tree, check=True)
    standalone = f"{package}-standalone"
    standalone_runtime = f"{runtime}-standalone"
    (tree / runtime).rename(tree / standalone_runtime)

    old_launcher = tree / "usr/bin" / launcher
    new_launcher = old_launcher.with_name(standalone)
    old_launcher.rename(new_launcher)
    helper = tree / "usr/lib" / standalone / "standalone_instance.py"
    helper.parent.mkdir(parents=True, exist_ok=True)
    helper.parent.chmod(0o755)
    shutil.copyfile(ROOT / "packaging/standalone_instance.py", helper)
    helper.chmod(0o644)
    if new_launcher.is_symlink():
        old_target = new_launcher.readlink()
        if old_target != Path(f"../../{runtime}/{launcher}"):
            raise ValueError(f"Unexpected launcher target in {source.name}")
        new_launcher.unlink()
        program = f"/{standalone_runtime}/{launcher}"
    else:
        launcher_text = new_launcher.read_text(encoding="utf-8")
        runtime_path = f"../lib/{package}"
        if launcher_text.count(runtime_path) != 1:
            raise ValueError(f"Unexpected launcher in {source.name}")
        runtime_launcher = tree / standalone_runtime / "launch-browser"
        runtime_launcher.write_text(
            launcher_text.replace(runtime_path, "."),
            encoding="utf-8",
        )
        runtime_launcher.chmod(0o755)
        program = f"/{standalone_runtime}/{runtime_launcher.name}"
    new_launcher.write_text(
        "#!/bin/sh\n"
        f'exec /usr/bin/python3 -IB /{helper.relative_to(tree)} {program} "$@"\n',
        encoding="utf-8",
    )
    new_launcher.chmod(0o755)

    desktop = tree / "usr/share/applications" / f"{launcher}.desktop"
    desktop = desktop.rename(desktop.with_name(f"{standalone}.desktop"))
    replacements = {
        "Exec": f"/usr/bin/{standalone}",
        "TryExec": f"/usr/bin/{standalone}",
        "Icon": standalone,
    }
    lines = []
    for line in desktop.read_text(encoding="utf-8").splitlines():
        key, _, _ = line.partition("=")
        if key != "NoDisplay":
            lines.append(f"{key}={replacements[key]}" if key in replacements else line)
    desktop.write_text("\n".join(lines) + "\n", encoding="utf-8")

    icon = tree / "usr/share/icons/hicolor/256x256/apps" / f"{launcher}.png"
    icon.rename(icon.with_name(f"{standalone}.png"))
    if package == "netmon-secure-browser":
        install_secure_browser_icon(tree, tree / standalone_runtime, standalone)
        stage_secure_browser_apparmor(tree, standalone_runtime)
        stage_profile_launcher_migration(tree, standalone_runtime)
    documentation = component_docs(tree, package)
    # The browser already ships its MIT notice as copyright.original.
    # Preserve both packages' copyright files and the Reader's LICENSE.
    if package == "netmon-secure-browser" and not os.path.lexists(
        documentation / "LICENSE"
    ):
        license_file = documentation / "LICENSE"
        shutil.copyfile(documentation / "copyright", license_file)
        license_file.chmod(0o644)
    documentation.rename(documentation.with_name(standalone))
    metadata = tree / "usr/share/metainfo" / f"{component}.metainfo.xml"
    metadata.parent.mkdir(parents=True)
    metadata.parent.chmod(0o755)
    shutil.copyfile(ROOT / "packaging" / metadata.name, metadata)
    metadata.chmod(0o644)
    stage_catalog(tree / "usr/share", metadata, standalone, standalone)

    control = control_dir / "control"
    lines = control.read_text(encoding="utf-8").splitlines()
    if f"Package: {package}" not in lines:
        raise ValueError(f"Unexpected package identity in {source.name}")
    payload = [
        path
        for path in sorted(tree.rglob("*"))
        if not path.is_relative_to(control_dir)
        and not path.is_symlink()
        and path.is_file()
    ]
    installed_size = (sum(path.stat().st_size for path in payload) + 1023) // 1024
    control.write_text(
        "\n".join(
            (
                f"Package: {standalone}"
                if line.startswith("Package: ")
                else (
                    f"{line}{STANDALONE_SUFFIX}"
                    if line.startswith("Version: ")
                    else (
                        f"Installed-Size: {installed_size}"
                        if line.startswith("Installed-Size: ")
                        else line
                    )
                )
            )
            for line in lines
        )
        + "\n",
        encoding="utf-8",
    )
    (control_dir / "md5sums").write_text(
        "".join(
            f"{digest(path, 'md5')}  {path.relative_to(tree)}\n" for path in payload
        ),
        encoding="utf-8",
    )


def build_package(source, destination, package, layout, inventory):
    """Convert one verified, private input and recheck the finished package."""
    with TemporaryDirectory(dir=destination.parent) as tree:
        payload = Path(tree) / "payload"
        stage(source, payload, package, *layout)
        # The Reader input has no usr/lib. Its new parent must not inherit
        # the builder's umask. Keep the historical r4 rebuild unchanged.
        if package == READER and reader_revision(
            inventory["reader_version"], inventory["reader_commit"]
        ):
            (payload / "usr/lib").chmod(0o755)
        subprocess.run(
            [
                "dpkg-deb",
                "--threads-max=2",
                "--root-owner-group",
                "--build",
                payload,
                destination,
            ],
            env=dict(os.environ, SOURCE_DATE_EPOCH=SOURCE_DATE_EPOCH),
            check=True,
        )
    check_qt_deb(destination, package + "-standalone", reader_inventory=inventory)


def build(output):
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    if os.path.lexists(output):
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="netmon-standalone-", dir=output.parent) as work:
        finished = Path(work)
        checksums = []
        for filename, package, *layout in PACKAGES:
            relative = Path(COMPONENT_DIR) / filename
            with TemporaryDirectory(prefix="package-tree-", dir=finished) as tree:
                source = Path(tree) / filename
                shutil.copyfile(ROOT / relative, source)
                if f"{digest(source)}  {relative}" not in pins:
                    raise ValueError(f"Unexpected source package: {filename}")
                build_package(
                    source,
                    finished / filename,
                    package,
                    layout,
                    load_inventory() if package == READER else None,
                )
            checksums.append(f"{digest(finished / filename)}  {filename}\n")
        (finished / "SHA256SUMS").write_text("".join(checksums), encoding="ascii")
        output.mkdir()
        for path in finished.iterdir():
            path.rename(output / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / DOWNLOAD_DIR)
    build(parser.parse_args().output.absolute())
