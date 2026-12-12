"""Inventory and guarded purge of Debian packages in config-files state."""

import errno
import fcntl
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

HELPER = "/usr/lib/netmon/netmon/core/package_residue.py"
DPKG_DIR = Path("/var/lib/dpkg")
PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]+(?::[a-z0-9][a-z0-9-]*)?")
RELEASE = re.compile(r"(\d+\.\d+\.\d+-\d+-[a-zA-Z0-9][a-zA-Z0-9.+-]*)$")
KERNEL_PREFIXES = (
    "linux-image-",
    "linux-modules-",
    "linux-main-modules-",
    "linux-objects-",
    "linux-headers-",
    "linux-signatures-",
)
SYSTEM_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}
MAX_SELECTION_BYTES = 1024 * 1024

# The sudo process can only load this module from the protected package tree.
BOOTSTRAP = f"""
import os, stat, sys
path = {HELPER!r}
current = "/"
for part in [""] + path.strip("/").split("/"):
    current = os.path.join(current, part)
    info = os.lstat(current)
    if info.st_uid != 0 or info.st_mode & 0o022:
        sys.exit("Unprotected NetMon package helper")
    if current == path:
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            sys.exit("Unsafe NetMon package helper")
    elif not stat.S_ISDIR(info.st_mode):
        sys.exit("Unsafe NetMon package helper directory")
os.execv("/usr/bin/python3", ["/usr/bin/python3", "-I", "-B", path])
"""


@dataclass(frozen=True)
class Residue:
    package: str
    version: str
    group: str


def _read_command(argv):
    completed = subprocess.run(
        argv,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        env=SYSTEM_ENV,
        check=False,
    )
    if completed.returncode:
        raise ValueError(
            completed.stderr.strip()
            or completed.stdout.strip()
            or f"{argv[0]} exited with code {completed.returncode}."
        )
    return completed.stdout


def _package_states():
    output = _read_command(
        [
            "/usr/bin/dpkg-query",
            "-W",
            "-f=${binary:Package}\t${db:Status-Abbrev}\t${Version}\n",
        ]
    )
    return [tuple(line.split("\t")) for line in output.splitlines()]


def _group(package, running, installed):
    name = package.split(":", 1)[0]
    if not name.startswith(KERNEL_PREFIXES):
        return "configuration"
    if name.endswith(f"-{running}"):
        return "running_kernel"
    if any(name.endswith(f"-{release}") for release in installed):
        return "installed_kernel"
    match = RELEASE.search(name)
    if not match:
        return "configuration"
    release = match.group(1)
    try:
        if Path(f"/boot/vmlinuz-{release}").is_file():
            return "installed_kernel"
    except OSError:
        return "configuration"
    return "old_kernel"


def scan():
    states = _package_states()
    running = os.uname().release
    installed = set()
    for package, status, _ in states:
        if package.startswith("linux-image-") and status[1:2] not in ("", "n", "c"):
            release = package.split(":", 1)[0].removeprefix("linux-image-")
            release = release.removeprefix("unsigned-")
            if release[:1].isdigit():
                installed.add(release)
    return sorted(
        (
            Residue(name, version, _group(name, running, installed))
            for name, status, version in states
            if status.strip() == "rc" and PACKAGE.fullmatch(name)
        ),
        key=lambda item: (item.group != "old_kernel", item.group, item.package),
    )


def configuration_files(package):
    if not PACKAGE.fullmatch(package):
        raise ValueError("Invalid package name.")
    output = _read_command(
        ["/usr/bin/dpkg-query", "-W", "-f=${Conffiles}", "--", package]
    )
    return [
        match.group(1)
        for line in output.splitlines()
        if (match := re.fullmatch(r"\s+(/.*?)\s+[0-9a-f]{32}(?:\s+.*)?", line))
    ]


def _require_current(selection):
    current = {item.package: item for item in scan()}
    if not selection or len({item.package for item in selection}) != len(selection):
        raise ValueError("Select one or more distinct package remnants.")
    for item in selection:
        if current.get(item.package) != item or item.group == "running_kernel":
            raise ValueError(f"Package must be checked again: {item.package}")


def _simulate(selection):
    packages = [item.package for item in selection]
    output = _read_command(["/usr/bin/apt-get", "-s", "purge", "--", *packages])
    remaining = set(packages)
    for line in output.splitlines():
        if not line.startswith(("Purg ", "Remv ", "Inst ", "Conf ")):
            continue
        operation, name, *_ = line.split()
        if name not in remaining and ":" not in name:
            matches = [item for item in remaining if item.split(":", 1)[0] == name]
            if len(matches) == 1:
                name = matches[0]
        if operation != "Purg" or name not in remaining:
            raise ValueError(f"APT proposed an additional package action: {line}")
        remaining.remove(name)
    if remaining:
        raise ValueError("APT did not confirm the entire selection.")


def preview(selection):
    _require_current(selection)
    _simulate(selection)


@contextmanager
def _dpkg_lock(name):
    fd = os.open(DPKG_DIR / name, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o640)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe package manager lock.")
        try:
            fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            raise ValueError(
                "The package manager is busy. Check the selection again later."
            ) from exc
        yield
    finally:
        os.close(fd)


def _purge(selection):
    with _dpkg_lock("lock-frontend"):
        with _dpkg_lock("lock"):
            preview(selection)
        # The child acquires the database lock. Keep the frontend lock held.
        subprocess.run(
            ["/usr/bin/dpkg", "--purge", "--", *(item.package for item in selection)],
            stdin=subprocess.DEVNULL,
            env={
                **SYSTEM_ENV,
                "DPKG_FRONTEND_LOCKED": "1",
                "DEBIAN_FRONTEND": "noninteractive",
            },
            check=True,
        )


def _read_selection(stream):
    raw = stream.read(MAX_SELECTION_BYTES + 1)
    if len(raw) > MAX_SELECTION_BYTES:
        raise ValueError("Package selection is too large.")
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("Invalid package selection.")
    selection = []
    for row in data:
        if not isinstance(row, dict) or set(row) != {"package", "version", "group"}:
            raise ValueError("Invalid package selection entry.")
        if not all(
            isinstance(value, str) for value in row.values()
        ) or not PACKAGE.fullmatch(row["package"]):
            raise ValueError("Invalid package selection entry.")
        selection.append(Residue(**row))
    return selection


def main():
    try:
        if (
            os.geteuid() != 0
            or os.path.abspath(__file__) != HELPER
            or len(sys.argv) != 1
        ):
            raise ValueError("Protected installed root helper required.")
        _purge(_read_selection(sys.stdin.buffer))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
