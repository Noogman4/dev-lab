#!/usr/bin/env python3
"""Read NetMon's canonical application version without importing the app."""

from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONSTANTS_FILE = ROOT / "netmon" / "config" / "constants.py"

# Release version scheme, identical to netmon/core/release_version.py (the
# release tooling runs from a snapshot without importing the app):
# ``1.1.22`` final release, ``1.1.22~beta1`` "NetMon 1.1.22 Public Beta 1".
_VERSION = re.compile(
    r"(?P<base>(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){1,3})"
    r"(?:~beta(?P<beta>[1-9][0-9]{0,3}))?"
)


def parse_release_version(value):
    """Return ``(base_tuple, beta_number_or_None)`` or ``None`` if invalid."""
    if not isinstance(value, str):
        return None
    match = _VERSION.fullmatch(value)
    if match is None:
        return None
    base = tuple(int(part) for part in match["base"].split("."))
    beta = int(match["beta"]) if match["beta"] else None
    return base, beta


def is_release_version(value):
    return parse_release_version(value) is not None


def is_prerelease(value):
    parsed = parse_release_version(value)
    return parsed is not None and parsed[1] is not None


def release_sort_key(value):
    """Sort key that matches ``dpkg --compare-versions`` for valid versions."""
    parsed = parse_release_version(value)
    if parsed is None:
        raise ValueError(f"Keine gueltige NetMon-Version: {value!r}")
    base, beta = parsed
    # A beta of X sorts below X itself (Debian ``~``), betas numerically.
    return base, (0, beta) if beta is not None else (1, 0)


def compare_release_versions(left, right):
    left_key, right_key = release_sort_key(left), release_sort_key(right)
    return (left_key > right_key) - (left_key < right_key)


def suite_revision(value, app_version):
    """Numeric Debian revision within one public beta, or None for other builds."""
    if not isinstance(value, str) or not is_prerelease(app_version):
        return None
    match = re.fullmatch(
        re.escape(app_version) + r"\+projectm([1-9][0-9]{0,5})\+suite([1-9][0-9]{0,5})",
        value,
    )
    return tuple(map(int, match.groups())) if match else None


def display_version(value):
    """``1.1.22~beta1`` -> ``1.1.22 Public Beta 1``; other strings unchanged."""
    parsed = parse_release_version(value)
    if parsed is None or parsed[1] is None:
        return str(value or "")
    base, beta = parsed
    return f"{'.'.join(map(str, base))} Public Beta {beta}"


def latest_metadata_error(latest, version):
    """Check that ``latest-version.json`` announces ``version``; else explain.

    Final release: top-level ``version`` names it (unchanged contract that
    every installed client reads). Public beta: either the same, or, to keep
    stable installations on the stable channel, an additional ``beta`` object
    names it while ``version`` stays on an older final release. Clients that
    run a beta consider both entries and update to the newer one, so a beta
    reaches later betas and the final release.
    """
    if not isinstance(latest, dict):
        return "latest-version.json ist kein Objekt"
    beta = latest.get("beta")
    if isinstance(beta, dict) and "package_version" in beta:
        if not suite_revision(beta["package_version"], beta.get("version")):
            return "latest-version.json: ungueltige Suite-Paketversion"
        if not is_release_version(latest.get("version")) or is_prerelease(
            latest["version"]
        ):
            return "latest-version.json: Suite braucht eine stabile Hauptversion"
    if latest.get("version") == version:
        beta = latest.get("beta")
        if beta is not None and not (
            isinstance(beta, dict) and is_prerelease(beta.get("version"))
        ):
            return "latest-version.json: ungueltiger beta-Eintrag"
        return None
    if not is_prerelease(version):
        return (
            f"latest-version.json: erwartet Version {version}, "
            f"gefunden {latest.get('version')!r}"
        )
    beta = latest.get("beta")
    if not isinstance(beta, dict) or beta.get("version") != version:
        return (
            f"latest-version.json: Beta {version} weder als version "
            "noch als beta.version eingetragen"
        )
    stable = latest.get("version")
    if (
        not is_release_version(stable)
        or is_prerelease(stable)
        or compare_release_versions(stable, version) >= 0
    ):
        return (
            "latest-version.json: version muss neben einer Beta eine aeltere "
            f"finale Version sein, gefunden {stable!r}"
        )
    return None


def read_netmon_version(path: Path = CONSTANTS_FILE) -> str:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "NETMON_APP_VERSION"
            for target in node.targets
        ):
            continue
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            version = node.value.value.strip()
            if version:
                return version
    raise ValueError(f"NETMON_APP_VERSION fehlt in {path}")


def website_package(latest, app_version):
    """The stable suite has native amd64 components. Legacy bundles keep all."""
    version = website_payload_version(latest, app_version)
    architecture = latest.get("package_architecture", "all")
    if architecture not in ("all", "amd64"):
        raise ValueError("Ungültige Architektur im Release")
    if architecture == "amd64" and (
        version != app_version or is_prerelease(app_version) or "beta" in latest
    ):
        raise ValueError("Das stabile Suite-Paket erfordert eine Finalversion")
    return f"netmon_{version}_{architecture}.deb"


def website_payload_version(latest, app_version):
    error = latest_metadata_error(latest, app_version)
    if error:
        raise ValueError(error)
    beta = latest.get("beta")
    if isinstance(beta, dict) and "package_version" in beta:
        if beta.get("version") != app_version:
            raise ValueError("Suite-Kanal stimmt nicht mit der App-Version überein")
        return latest["version"]
    return app_version


def website_beta_suite(latest, app_version):
    """Only a separate, explicitly declared beta channel ships a second DEB."""
    if website_payload_version(latest, app_version) == app_version:
        return None
    _, number = suite_revision(latest["beta"]["package_version"], app_version)
    if number == 17:
        raise ValueError("Suite 17 ist als Download gesperrt")
    return f"netmonroots-suite{number}-amd64.deb"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--website-payload", action="store_true")
    mode.add_argument("--website-package", action="store_true")
    mode.add_argument("--website-beta-suite", action="store_true")
    options = cli.parse_args()
    version = read_netmon_version()
    if options.website_beta_suite:
        latest = json.loads((ROOT / "site/latest-version.json").read_bytes())
        version = website_beta_suite(latest, version) or ""
    elif options.website_payload or options.website_package:
        latest = json.loads((ROOT / "site/latest-version.json").read_bytes())
        selector = (
            website_package if options.website_package else website_payload_version
        )
        version = selector(latest, version)
    print(version)
