#!/usr/bin/env python3
"""Build a local amd64 Secure Browser DEB using a pinned Qt environment."""

import argparse
from base64 import urlsafe_b64encode
import hashlib
from importlib import metadata
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from netmon_browser_apparmor_packaging import SECURE_BROWSER_BWRAP
from netmon_qt_runtime import check_qt_runtime

ROOT = Path(__file__).resolve().parents[1]
BROWSER = ROOT / "secure-browser"
PACKAGE = "netmon-secure-browser"
VERSION = "0.1.0~local10"
QT_VERSION = "6.11.3"
PYTHON_VERSION = (3, 12)
DEPENDENCIES = (
    "python3 (>= 3.12)",
    "python3 (<< 3.13)",
    "bash",
    "apt",
    "dpkg",
    "bubblewrap (>= 0.9.0)",
    "weston",
    "pipewire",
    "pipewire-pulse",
    "wireplumber",
    "pulseaudio-utils",
    "libc6 (>= 2.39)",
    "libstdc++6",
    "libdbus-1-3",
    "libegl1",
    "libfontconfig1",
    "libgl1",
    "libglib2.0-0t64",
    "libwayland-client0",
    "libwayland-cursor0",
    "libx11-xcb1",
    "libxcb-cursor0",
    "libxcb-icccm4",
    "libxcb-image0",
    "libxcb-keysyms1",
    "libxcb-render-util0",
    "libxcb-xkb1",
    "libxkbcommon0",
    "libxkbcommon-x11-0",
)
LAUNCHER = """#!/bin/sh
set -eu
app_dir=$(CDPATH='' cd -- "${0%/*}/../lib/netmon-secure-browser" && pwd -P)
python="$app_dir/runtime/bin/python3"
if [ "${1:-}" = "--check-runtime" ]; then
    exec "$python" -IB -c 'from PySide6.QtCore import qVersion; from PySide6.QtWidgets import QApplication; app = QApplication(["secure-browser", "-platform", "offscreen"]); print(qVersion())'
fi
exec "$python" -IB -m secure_browser -qwindowicon "$app_dir/secure-browser.png" "$@"
"""
DESKTOP = """[Desktop Entry]
Type=Application
Name=Secure Browser
Exec=/usr/bin/secure-browser
TryExec=/usr/bin/secure-browser
Icon=secure-browser
Terminal=false
Categories=Network;WebBrowser;
StartupWMClass=secure-browser
NoDisplay=true
"""


def _copy_verified_distribution(name, destination):
    distribution = metadata.distribution(name)
    if distribution.version != QT_VERSION:
        raise ValueError(f"{name} {QT_VERSION} required, found {distribution.version}")
    for entry in distribution.files or ():
        relative = Path(entry)
        # Omit console scripts, cache files and build-only SDK resources.
        if (
            ".." in relative.parts
            or relative.is_absolute()
            or "__pycache__" in relative.parts
        ):
            continue
        if len(relative.parts) > 1 and relative.parts[1] in {"include", "typesystems"}:
            continue
        if relative.name == "RECORD" or entry.hash is None:
            continue
        source = Path(distribution.locate_file(entry))
        if not source.is_file() or source.is_symlink() or entry.hash.mode != "sha256":
            raise ValueError(f"Unsupported runtime file: {relative}")
        with source.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").digest()
        if urlsafe_b64encode(digest).rstrip(b"=").decode() != entry.hash.value:
            raise ValueError(f"Runtime checksum mismatch: {relative}")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        target.chmod(0o755 if source.stat().st_mode & 0o111 else 0o644)


def _prepare_runtime(app_root):
    runtime = app_root / "runtime"
    bin_dir = runtime / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python3").symlink_to("/usr/bin/python3")
    (runtime / "pyvenv.cfg").write_text(
        "home = /usr/bin\ninclude-system-site-packages = false\n", encoding="ascii"
    )
    lib = runtime / "lib/python3.12/site-packages"
    for distribution in ("PySide6-Essentials", "shiboken6"):
        _copy_verified_distribution(distribution, lib)
    shutil.copytree(
        BROWSER / "src/secure_browser",
        lib / "secure_browser",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    wrapper = app_root / SECURE_BROWSER_BWRAP
    shutil.copyfile(ROOT / "packaging/netmon-browser-bwrap", wrapper)
    wrapper.chmod(0o755)


def install_secure_browser_icon(tree, app_root, icon_name="secure-browser"):
    asset = ROOT / "netmon/ui/assets/secure-browser.png"
    icon = tree / "usr/share/icons/hicolor/256x256/apps" / f"{icon_name}.png"
    icon.parent.mkdir(parents=True, exist_ok=True)
    for destination in (app_root / "secure-browser.png", icon):
        shutil.copyfile(asset, destination)
        destination.chmod(0o644)


def stage_profile_launcher_migration(tree, runtime):
    """Add the per-user migration when the packaged runtime supports it."""
    runtime = Path(runtime) / "runtime"
    module = (
        runtime
        / "lib/python3.12/site-packages/secure_browser/services/firefox"
        / "profile_launcher_migration.py"
    )
    if not (tree / module).is_file():
        return
    postinst = tree / "DEBIAN/postinst"
    script = rf"""if [ "${{1:-}}" = configure ] && [ -z "${{DPKG_ROOT:-}}" ]; then
    while IFS=: read -r user unused uid gid description home shell; do
        case "$uid" in ""|*[!0-9]*) continue ;; esac
        [ "$uid" -ge 1000 ] && [ "$uid" -lt 65534 ] || continue
        case "$home" in /*) ;; *) continue ;; esac
        /usr/bin/timeout --kill-after=5s 30s \
            /usr/sbin/runuser -u "$user" -- /usr/bin/env -i HOME="$home" PATH=/usr/bin:/bin \
            /{runtime}/bin/python3 -IB \
            -m secure_browser.services.firefox.profile_launcher_migration </dev/null ||
            printf 'Secure Browser: Profilstarter für %s nicht vollständig umgestellt (Status %s).\n' "$user" "$?" >&2
    done < /etc/passwd
fi
"""
    if postinst.exists():
        original = postinst.read_text()
        body, separator, tail = original.rpartition("\nexit 0")
        if not separator or tail.strip():
            raise ValueError("Unexpected postinst ending for Secure Browser migration")
        script = body + "\n" + script + "exit 0\n"
    else:
        script = "#!/bin/sh\nset -eu\n" + script + "exit 0\n"
    postinst.write_text(script)
    postinst.chmod(0o755)


def build(output):
    if (
        sys.version_info[:2] != PYTHON_VERSION
        or subprocess.check_output(
            ["/usr/bin/dpkg", "--print-architecture"], text=True
        ).strip()
        != "amd64"
    ):
        raise ValueError("This build requires Python 3.12 and amd64")
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with TemporaryDirectory(prefix="netmon-secure-browser-") as work:
        tree = Path(work) / "package"
        app_root = tree / "usr/lib" / PACKAGE
        _prepare_runtime(app_root)
        install_secure_browser_icon(tree, app_root)
        launcher = tree / "usr/bin/secure-browser"
        launcher.parent.mkdir(parents=True)
        launcher.write_text(LAUNCHER, encoding="utf-8")
        launcher.chmod(0o755)
        desktop = tree / "usr/share/applications/secure-browser.desktop"
        desktop.parent.mkdir(parents=True)
        desktop.write_text(DESKTOP, encoding="utf-8")
        docs = tree / "usr/share/doc" / PACKAGE
        docs.mkdir(parents=True)
        shutil.copyfile(BROWSER / "LICENSE", docs / "copyright")
        shutil.copyfile(BROWSER / "LICENSE-MIT", docs / "copyright.original")
        control = tree / "DEBIAN"
        control.mkdir()
        (control / "control").write_text(
            f"Package: {PACKAGE}\nVersion: {VERSION}\nArchitecture: amd64\n"
            "Maintainer: NetMonRoots <support@netmonroots.com>\n"
            "Section: web\nPriority: optional\n"
            f"Depends: {', '.join(DEPENDENCIES)}\n"
            "Description: NetMonRoots Secure Browser profile manager\n"
            " Separate Firefox profiles in Bubblewrap with a Qt desktop interface.\n",
            encoding="utf-8",
        )
        sums = []
        for path in sorted(tree.rglob("*")):
            if path.is_dir():
                path.chmod(0o755)
            elif not path.is_symlink():
                path.chmod(0o755 if path.stat().st_mode & 0o111 else 0o644)
                if not path.is_relative_to(control):
                    with path.open("rb") as handle:
                        digest = hashlib.file_digest(handle, "md5").hexdigest()
                    sums.append(f"{digest}  {path.relative_to(tree)}\n")
        tree.chmod(0o755)
        manifest = control / "md5sums"
        manifest.write_text("".join(sums), encoding="utf-8")
        manifest.chmod(0o644)
        version = check_qt_runtime(tree, PACKAGE)
        loaded = subprocess.check_output(
            [str(launcher), "--check-runtime"], text=True, timeout=20
        ).strip()
        if loaded != version or loaded != QT_VERSION:
            raise ValueError(
                f"Qt {QT_VERSION} erwartet, verpackt {version}, geladen {loaded}"
            )
        print(loaded)
        subprocess.run(
            [
                "/usr/bin/dpkg-deb",
                "--threads-max=2",
                "--root-owner-group",
                "--build",
                str(tree),
                str(output),
            ],
            check=True,
        )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / f"dist/{PACKAGE}_{VERSION}_amd64.deb"
    )
    print(build(parser.parse_args().output))
