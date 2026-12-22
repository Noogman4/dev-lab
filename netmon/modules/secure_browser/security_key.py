"""Opt-in USB CTAPHID access for a single managed browser profile."""

import errno
import fcntl
import os
from pathlib import Path
import re
import stat
import struct
import tempfile

from tools.secure_browser_manager.browser_container_builder import (
    SANDBOX_START_COMMAND,
    detect_start_command,
    maintenance_read,
    maintenance_unlink,
    maintenance_write,
)

_SETTING = "fido-usb-enabled"
_HIDRAW_CLASS = Path("/sys/class/hidraw")
_DEVICE_DIR = Path("/dev")
_USB_BUS = 3
_HIDIOCGRAWINFO = 0x80084803
_HIDIOCGRDESCSIZE = 0x80044801
_HIDIOCGRDESC = 0x90044802
# The standard 64-byte CTAPHID report descriptor. Requiring the whole
# descriptor excludes HID interfaces containing additional collections.
_CTAPHID = bytes.fromhex(
    "06 d0 f1 09 01 a1 01 09 20 15 00 26 ff 00 75 08 95 40 81 02 "
    "09 21 15 00 26 ff 00 75 08 95 40 91 02 c0"
)


class SecurityKeyUnavailable(RuntimeError):
    """The optional FIDO interface cannot be made available safely."""


def profile_supported(container: Path) -> bool:
    return detect_start_command(container / "start.sh") == SANDBOX_START_COMMAND


def enabled(container: Path) -> bool:
    try:
        return maintenance_read(container / _SETTING, limit=2) == b"1\n"
    except FileNotFoundError:
        return False


def set_enabled(container: Path, value: bool) -> None:
    if value:
        maintenance_write(container / _SETTING, b"1\n", mode=0o600)
    else:
        maintenance_unlink(container / _SETTING)


def _candidates():
    for entry in sorted(_HIDRAW_CLASS.glob("hidraw*")):
        if not re.fullmatch(r"hidraw[0-9]+", entry.name):
            continue
        try:
            if (entry / "device/report_descriptor").read_bytes() != _CTAPHID:
                continue
            bus = next(
                line.partition("=")[2].partition(":")[0]
                for line in (entry / "device/uevent").read_text().splitlines()
                if line.startswith("HID_ID=")
            )
            if int(bus, 16) == _USB_BUS:
                major, minor = (entry / "dev").read_text().split(":")
                yield entry.name, os.makedev(int(major), int(minor))
        except (OSError, StopIteration, ValueError):
            continue


def _kernel_confirms_fido(fd: int) -> bool:
    info = fcntl.ioctl(fd, _HIDIOCGRAWINFO, bytes(8))
    if struct.unpack("=Ihh", info)[0] != _USB_BUS:
        return False
    size = fcntl.ioctl(fd, _HIDIOCGRDESCSIZE, bytes(4))
    if struct.unpack("=I", size)[0] != len(_CTAPHID):
        return False
    descriptor = bytearray(4100)
    struct.pack_into("=I", descriptor, 0, len(_CTAPHID))
    fcntl.ioctl(fd, _HIDIOCGRDESC, descriptor)
    return descriptor[4 : 4 + len(_CTAPHID)] == _CTAPHID


def _device_view(root: Path, name: str, number: int) -> None:
    """Supply libudev with only the checked interface's enumeration data."""
    device = root / "devices/netmon-fido/hidraw" / name
    hidraw = root / "class/hidraw"
    device.mkdir(parents=True)
    hidraw.mkdir(parents=True)
    (hidraw / name).symlink_to(f"../../devices/netmon-fido/hidraw/{name}")
    (device / "subsystem").symlink_to("../../../../class/hidraw")
    (device / "uevent").write_text(
        f"MAJOR={os.major(number)}\nMINOR={os.minor(number)}\nDEVNAME={name}\n",
        encoding="ascii",
    )


def attach(stack) -> tuple[list[str], tuple[int, ...]]:
    candidates = list(_candidates())
    if not candidates:
        raise SecurityKeyUnavailable(
            "Kein unterstützter USB-Sicherheitsschlüssel gefunden. Bitte vor dem Browserstart einstecken."
        )
    if len(candidates) != 1:
        raise SecurityKeyUnavailable(
            "Bitte nur einen USB-Sicherheitsschlüssel anschließen."
        )
    name, number = candidates[0]
    try:
        node = os.open(_DEVICE_DIR / name, os.O_PATH | os.O_NOFOLLOW)
        stack.callback(os.close, node)
        info = os.fstat(node)
        if not stat.S_ISCHR(info.st_mode) or info.st_rdev != number:
            raise SecurityKeyUnavailable(
                "Die FIDO-Schnittstelle hat sich beim Start geändert."
            )

        # Keep a real hidraw open for the lifetime of the browser namespace.
        # Linux does not recycle its minor after disconnect until the last close.
        fd = os.open(f"/proc/self/fd/{node}", os.O_RDWR | os.O_NONBLOCK)
        stack.callback(os.close, fd)
        if not _kernel_confirms_fido(fd):
            raise SecurityKeyUnavailable(
                "Linux konnte die FIDO-Schnittstelle nicht bestätigen."
            )

        root = Path(
            stack.enter_context(tempfile.TemporaryDirectory(prefix="netmon-fido-"))
        )
        _device_view(root, name, number)
        sysfs = os.open(root, os.O_PATH | os.O_DIRECTORY)
        stack.callback(os.close, sysfs)
    except OSError as exc:
        if exc.errno in {errno.EACCES, errno.EPERM}:
            raise SecurityKeyUnavailable(
                "Linux verweigert den Zugriff auf den USB-Sicherheitsschlüssel."
            ) from exc
        raise SecurityKeyUnavailable(
            "Der USB-Sicherheitsschlüssel ist nicht mehr verfügbar."
        ) from exc

    return [
        "--dev-bind",
        f"/proc/self/fd/{fd}",
        f"/dev/{name}",
        "--ro-bind-fd",
        str(sysfs),
        "/sys",
        "--setenv",
        "SYSTEMD_DEVICE_VERIFY_SYSFS",
        "0",
        "--sync-fd",
        str(fd),
    ], (fd, sysfs)
