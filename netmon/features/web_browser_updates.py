"""Update the internal browser from Mozilla's signed ESR APT repository."""

from contextlib import closing
from dataclasses import dataclass
import http.client
import json
from pathlib import Path
import re
import subprocess

from netmon.core import mozilla_esr_apt
from netmon.core.privilege_launcher import (
    _protected_executable,
    trusted_system_executable,
)
from netmon.modules.secure_browser import session

Version = tuple[int, int, int]
_MOZILLA_HOST = "product-details.mozilla.org"
_MOZILLA_PATH = "/1.0/firefox_versions.json"
_MAX_RESPONSE_BYTES = 16 * 1024
_ESR = r"([0-9]{1,4})\.([0-9]{1,4})(?:\.([0-9]{1,4}))?esr"


@dataclass(frozen=True)
class UpdateStatus:
    installed: Version | None
    latest: Version
    updated: bool


class UpdateCancelled(Exception):
    pass


def version_label(version: Version) -> str:
    return ".".join(map(str, version))


def installed_version() -> Version | None:
    try:
        return session.internal_browser_version()
    except (OSError, session.BrowserSandboxError):
        return None


def installed_status():
    """Report a rejected active runtime even when the remote check is offline."""
    try:
        _, version, fallback = session._select_internal_runtime()
        return version, fallback
    except (OSError, session.BrowserSandboxError):
        return None, False


def latest_esr_release() -> str:
    with closing(http.client.HTTPSConnection(_MOZILLA_HOST, timeout=5)) as connection:
        connection.request("GET", _MOZILLA_PATH, headers={"Accept": "application/json"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise ValueError(f"Mozilla HTTP {response.status}")
            data = response.read(_MAX_RESPONSE_BYTES + 1)
    if len(data) > _MAX_RESPONSE_BYTES:
        raise ValueError("Mozilla response is too large")
    release = json.loads(data)
    value = release.get("FIREFOX_ESR") if isinstance(release, dict) else None
    if not isinstance(value, str):
        raise ValueError("Mozilla did not provide a valid Firefox ESR version")
    esr_version(value)
    return value


def esr_version(release: str) -> Version:
    match = re.fullmatch(_ESR, release)
    if match is None:
        raise ValueError("Invalid Firefox ESR version")
    return int(match[1]), int(match[2]), int(match[3] or 0)


def available_release_status():
    return UpdateStatus(installed_version(), esr_version(latest_esr_release()), False)


def _install_package(candidate, *, repair=False):
    if not Path(mozilla_esr_apt.HELPER).is_file():
        raise RuntimeError(
            "Installiere zuerst dieses NetMon-Paket mit dem ESR-Updatehelfer."
        )
    helper = _protected_executable(mozilla_esr_apt.HELPER)
    cmd = [trusted_system_executable("pkexec"), helper, candidate.version]
    if repair:
        cmd.append("--repair")
    completed = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    if completed.returncode == 126:
        raise UpdateCancelled
    if completed.returncode:
        detail = completed.stderr.strip()
        raise RuntimeError(
            detail[-1000:] or "Das Firefox-ESR-Paket konnte nicht installiert werden."
        )


def update_browser(progress, cancelled) -> UpdateStatus:
    if cancelled.is_set():
        raise UpdateCancelled
    candidate = mozilla_esr_apt.available_package()
    latest = candidate.release
    try:
        runtime = session._internal_browser_runtime(session.FIREFOX_DIR)
        installed = session._runtime_version(runtime)
    except (OSError, session.BrowserSandboxError):
        runtime, installed = None, None
    official = mozilla_esr_apt.installed_package()
    if installed is not None and installed > latest:
        return UpdateStatus(installed, latest, False)
    try:
        active = mozilla_esr_apt.active_runtime()
    except (OSError, mozilla_esr_apt.RuntimeStateError):
        active = None
    if (
        active is not None
        and runtime == active.directory
        and active.version == candidate.version == official
        and installed == latest
    ):
        return UpdateStatus(installed, latest, False)
    if official is not None and mozilla_esr_apt.newer_than(official, candidate.version):
        if installed is None or installed < latest:
            raise RuntimeError(
                "Mozilla bietet derzeit kein gleiches oder neueres Paket an."
            )
        return UpdateStatus(installed, latest, False)
    if cancelled.is_set():
        raise UpdateCancelled
    progress("installing")
    _install_package(candidate, repair=official == candidate.version)
    active = mozilla_esr_apt.active_runtime()
    runtime = session._internal_browser_runtime(session.FIREFOX_DIR)
    if (
        active is None
        or active.version != candidate.version
        or runtime != active.directory
        or session._runtime_version(runtime) != latest
    ):
        raise RuntimeError(
            "NetMon konnte die installierte Mozilla-Basis nicht übernehmen."
        )
    return UpdateStatus(latest, latest, True)
