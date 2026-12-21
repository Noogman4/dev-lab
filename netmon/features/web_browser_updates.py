"""Read-only update checks for the internal browser's Firefox ESR runtime."""

from contextlib import closing
from dataclasses import dataclass
import http.client
import json
import re
import subprocess

from netmon.modules.secure_browser import session

Version = tuple[int, int, int]
_MOZILLA_HOST = "product-details.mozilla.org"
_MOZILLA_PATH = "/1.0/firefox_versions.json"
_MAX_RESPONSE_BYTES = 16 * 1024
_PACKAGE = "netmon-web-browser-esr"
_ESR = r"([0-9]{1,4})\.([0-9]{1,4})(?:\.([0-9]{1,4}))?esr"


@dataclass(frozen=True)
class UpdateStatus:
    installed: Version | None
    latest: Version
    package_available: bool | None


def version_label(version: Version) -> str:
    return ".".join(map(str, version))


def installed_version() -> Version | None:
    try:
        return session.internal_browser_version()
    except (OSError, session.BrowserSandboxError):
        return None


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


def _has_esr_package(latest: Version) -> bool | None:
    try:
        result = subprocess.run(
            ["/usr/bin/apt-cache", "policy", _PACKAGE],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    match = re.search(rf"(?m)^\s*Candidate: {_ESR}\+netmon[0-9]+\s*$", result.stdout)
    if match is None:
        return False
    candidate = int(match[1]), int(match[2]), int(match[3] or 0)
    return candidate >= latest


def check_for_update() -> UpdateStatus:
    installed = installed_version()
    latest = esr_version(latest_esr_release())
    package = (
        _has_esr_package(latest) if installed is None or latest > installed else None
    )
    return UpdateStatus(installed, latest, package)
