"""Read NetworkManager connectivity and handle NetMon's fallback probe."""

import json
import os
import subprocess
import time
from dataclasses import dataclass

_SERVICE = "org.freedesktop.NetworkManager"
_OBJECT = "/org/freedesktop/NetworkManager"
_PROPERTIES = "org.freedesktop.DBus.Properties"
_ENABLED = "ConnectivityCheckEnabled"
_BUSCTL = "/usr/bin/busctl"
_PING_INTERVAL_SECONDS = 60


class ConnectivityError(RuntimeError):
    """A failed status query or change, identified by a UI message key."""


@dataclass(frozen=True)
class ConnectivityStatus:
    available: bool
    enabled: bool
    uri: str
    connectivity: int
    network_state: int
    primary_connection: str = ""

    @property
    def reports_internet(self) -> bool:
        return self.available and self.enabled and self.connectivity == 4


@dataclass(frozen=True)
class PingResult:
    network: tuple
    system_status: ConnectivityStatus | None
    started_at: float
    reachable: bool


def probe_internet(network: tuple = (), previous_ping: PingResult | None = None):
    try:
        status = read_status()
    except ConnectivityError:
        status = None
    if status is not None and status.reports_internet:
        return True, None

    now = time.monotonic()
    if (
        previous_ping is not None
        and previous_ping.network == network
        and previous_ping.system_status == status
        and now - previous_ping.started_at < _PING_INTERVAL_SECONDS
    ):
        return previous_ping.reachable, previous_ping

    reachable = _ping_internet()
    return reachable, PingResult(network, status, now, reachable)


def _ping_internet() -> bool:
    try:
        for target in ("1.1.1.1", "8.8.8.8"):
            result = subprocess.run(
                ["ping", "-c", "1", "-W", "1", target],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2,
                check=False,
                text=True,
            )
            if result.returncode == 0:
                return True
    except (OSError, subprocess.TimeoutExpired):
        pass
    return False


def _call(*args: str, interactive: bool = False) -> str:
    timeout = 15 if interactive else 2
    try:
        result = subprocess.run(
            [
                _BUSCTL,
                "--system",
                "--auto-start=no",
                "--json=short",
                f"--timeout={timeout}s",
                f"--allow-interactive-authorization={'yes' if interactive else 'no'}",
                *args,
            ],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout + 1,
            env=dict(os.environ, LC_ALL="C"),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ConnectivityError("timeout") from exc
    except OSError as exc:
        raise ConnectivityError("unavailable") from exc
    if result.returncode == 0:
        return result.stdout
    error = result.stderr.lower()
    if any(message in error for message in ("timed out", "timeout", "no reply")):
        raise ConnectivityError("timeout")
    if (
        any(
            message in error
            for message in (
                "not authorized",
                "permission denied",
                "access denied",
                "not permitted",
            )
        )
        and "failed to connect to bus" not in error
    ):
        raise ConnectivityError("denied")
    if any(
        message in error
        for message in (
            "failed to connect to bus",
            "serviceunknown",
            "no such name",
            "was not provided",
            "name has no owner",
            "does not exist",
            "name is not activatable",
        )
    ):
        raise ConnectivityError("unavailable")
    raise ConnectivityError("failed")


def read_status() -> ConnectivityStatus:
    response = _call("call", _SERVICE, _OBJECT, _PROPERTIES, "GetAll", "s", _SERVICE)
    try:
        (properties,) = json.loads(response)["data"]
        available = properties["ConnectivityCheckAvailable"]["data"]
        enabled = properties[_ENABLED]["data"]
        uri = properties["ConnectivityCheckUri"]["data"]
        connectivity = properties["Connectivity"]["data"]
        network_state = properties["State"]["data"]
        primary_connection = properties.get("PrimaryConnection", {"data": ""})["data"]
    except (ValueError, TypeError, KeyError) as exc:
        raise ConnectivityError("failed") from exc
    if (
        type(available) is not bool
        or type(enabled) is not bool
        or not isinstance(uri, str)
        or type(connectivity) is not int
        or type(network_state) is not int
        or not isinstance(primary_connection, str)
    ):
        raise ConnectivityError("failed")
    return ConnectivityStatus(
        available, enabled, uri, connectivity, network_state, primary_connection
    )


def set_enabled(enabled: bool) -> None:
    current = read_status()
    if not current.available:
        raise ConnectivityError("not_configured")
    if current.enabled != enabled:
        _call(
            "set-property",
            _SERVICE,
            _OBJECT,
            _SERVICE,
            _ENABLED,
            "b",
            "true" if enabled else "false",
            interactive=True,
        )
