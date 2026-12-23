#!/usr/bin/env python3
"""Fail when current release metadata disagrees with the app version."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from read_netmon_version import (
    ROOT,
    is_release_version,
    read_netmon_version,
    suite_revision,
    website_beta_suite,
    website_payload_version,
    website_package,
)


def check_suite_package(beta, config):
    from netmon_qt_runtime import check_qt_deb

    version = beta["package_version"]
    _, suite = suite_revision(version, beta["version"])
    filename = f"netmonroots-suite{suite}-amd64.deb"
    package = ROOT / "site/packages" / filename
    fields = subprocess.check_output(
        ["dpkg-deb", "-f", str(package), "Package", "Version", "Architecture"],
        text=True,
    ).splitlines()
    if fields != ["Package: netmon", f"Version: {version}", "Architecture: amd64"]:
        raise ValueError("Suite-DEB: falscher Paketname, Version oder Architektur")
    with package.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    products = (package.parent / "SHA256SUMS").read_text().splitlines()
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    if (
        f"{digest}  {filename}" not in products
        or f"{digest}  site/packages/{filename}" not in pins
    ):
        raise ValueError(
            "Suite-DEB stimmt nicht mit den veröffentlichten Prüfsummen und dem Build-Pin überein"
        )
    check_qt_deb(package, "netmon")
    product_id = f"netmonroots-suite{suite}"
    entry = re.search(r'"' + re.escape(product_id) + r'"\s*=>\s*\[([^\]]*)\]', config)
    if entry is None or f'"target" => "/packages/{filename}"' not in entry[1]:
        raise ValueError("Suite-DEB fehlt in der Download-Konfiguration")
    for lang in ("", "en/"):
        page = (ROOT / "site" / lang / "downloads.html").read_text()
        if f"/download.php?id={product_id}&amp;" not in page:
            raise ValueError(f"{lang}downloads.html: Suite-Download fehlt")


def check_download_verification(package_filename, public_key, *, reader_inventory=None):
    from netmon_qt_runtime import BROWSER, READER, check_qt_deb

    # The production snapshot builds the primary DEB after this preflight.
    # Also check any existing local download for the selected release.
    if package_filename.endswith("_amd64.deb"):
        for directory in (ROOT / "dist", ROOT / "site/dist"):
            suite = directory / package_filename
            if suite.is_symlink():
                raise ValueError(f"Verlinktes Suite-DEB: {suite}")
            if suite.exists():
                if not suite.is_file():
                    raise ValueError(f"Keine reguläre Suite-Datei: {suite}")
                check_qt_deb(suite, "netmon", reader_inventory=reader_inventory)
    assets = {}
    for line in (ROOT / "packaging/release-assets.sha256").read_text().splitlines():
        _, _, path = line.partition("  ")
        if path.startswith(("dist/standalone-system/", "dist/radio-website/")):
            assets[Path(path).name] = ROOT / path
    pages = {
        language: (ROOT / "site" / language / "downloads.html").read_text()
        for language in ("", "en/")
    }

    downloads = [("netmon-deb", package_filename, "dist")]
    downloads.extend(
        (product, f"{product}-amd64.deb", "packages")
        for product in ("secure-browser", "linux-command-reader", "netmon-radio")
    )
    for product, filename, directory in downloads:
        package = assets.get(filename)
        if directory == "packages" and package is None:
            raise ValueError(f"Release-Pin fehlt: {filename}")
        expected = [
            f"/download.php?id={product}&amp;",
            'class="product-verification"',
            "verify/RELEASE-SHA256SUMS",
            "verify/RELEASE-SHA256SUMS.minisig",
            f'{directory}/{filename}"',
            f"-P '{public_key}'",
        ]
        # A source checkout need not contain the large ignored DEBs. The
        # production snapshot loader always requires the pinned inputs.
        if package is not None and package.is_file():
            component = {"secure-browser": BROWSER, "linux-command-reader": READER}.get(
                product
            )
            if component:
                check_qt_deb(
                    package,
                    component + "-standalone",
                    reader_inventory=reader_inventory if component == READER else None,
                )
            version = subprocess.check_output(
                ["dpkg-deb", "-f", str(package), "Version"], text=True
            ).strip()
            size = round(package.stat().st_size / 1_000_000)
            expected.extend(
                [
                    f'<p class="download-label">Standalone · {version}</p>',
                    f"<small>Linux · amd64 · {size} MB</small>",
                ]
            )
        for language, page in pages.items():
            marker = f'<article class="download-card product-row" id="{product}">'
            card = page.partition(marker)[2].partition("</article>")[0]
            for snippet in expected:
                if snippet not in card:
                    raise ValueError(
                        f"{language}downloads.html: {product}: fehlt {snippet!r}"
                    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--package-only",
        action="store_true",
        help="Check a local test package without advancing published website metadata.",
    )
    options = parser.parse_args()
    version = read_netmon_version()
    errors: list[str] = []
    if not is_release_version(version):
        errors.append(
            f"netmon/config/constants.py: {version!r} ist weder Release "
            "(1.1.22) noch Public Beta (1.1.22~beta1)"
        )

    public_key_path = ROOT / "docs" / "security" / "netmonroots.minisign.pub"
    public_key_lines = [
        line.strip()
        for line in public_key_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(public_key_lines) != 2 or not public_key_lines[1].startswith("RW"):
        errors.append(f"{public_key_path.relative_to(ROOT)}: ungueltiges Key-Format")
        public_key_id = ""
        public_key = ""
    else:
        public_key_id = public_key_lines[0].rsplit(" ", 1)[-1]
        public_key = public_key_lines[1]

    stable = version
    package_filename = f"netmon_{version}_all.deb"
    latest_path = ROOT / "site" / "latest-version.json"
    if options.package_only:
        # The package-only check also works without a website checkout.
        release_readme = (ROOT / "README.md").read_text()
        suite = f"netmon_{version}_amd64.deb"
        if "~beta" not in version and suite in release_readme:
            package_filename = suite
    else:
        from netmon_reader_runtime import check_updates, load_inventory

        # Both signed builds require NETMON_RELEASE_COMMIT. A local metadata
        # check can run on a development machine without the builder's APT lists.
        inventory = None
        try:
            inventory = load_inventory()
            if os.environ.get("NETMON_RELEASE_COMMIT"):
                check_updates(inventory)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            errors.append(f"Reader: {exc}")

        latest = json.loads(latest_path.read_text(encoding="utf-8"))
        try:
            stable = website_payload_version(latest, version)
            package_filename = website_package(latest, version)
            config = (ROOT / "site/download-config.php").read_text()
            if stable != version:
                website_beta_suite(latest, version)
                check_suite_package(latest["beta"], config)
            elif '"netmonroots-suite' in config:
                raise ValueError(
                    "Beta-Suite braucht einen eigenen Eintrag beta.package_version"
                )
            check_download_verification(
                package_filename, public_key, reader_inventory=inventory
            )
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            errors.append(f"site/{exc}")

    required_snippets = {
        "README.md": [package_filename],
        "SECURITY.md": [f"`{stable}` | Yes", public_key_id, public_key],
        "docs/README.md": [f"Paket- und App-Stand: `{version}`"],
        "docs/CONFIGURATION.md": [f"constants.py`: `{version}`"],
        "docs/DEB_PACKAGING_PLAN.md": [f"Paketstand: `{version}`"],
        "docs/CHANGELOG.md": [f"Version {version}"],
        "packaging/changelog": [f"netmon ({version})"],
        "packaging/netmon.1": [f'"NetMon {version}"'],
        "packaging/netmon-uninstall.1": [f'"NetMon {version}"'],
        "site/download-config.php": [
            f"NetMon {stable} package",
            package_filename,
            f"netmon_dokumentation_{stable}.html",
            f"netmon_dokumentation_{stable}.pdf",
            "netmon_security_audit_2026_r13.pdf",
        ],
        "site/index.html": [f"<strong>{stable}</strong>"],
        "site/en/index.html": [f"<strong>{stable}</strong>"],
        "site/downloads.html": [
            package_filename,
            public_key_id,
            public_key,
        ],
        "site/en/downloads.html": [
            package_filename,
            public_key_id,
            public_key,
        ],
        "site/docs.html": [f"netmon_dokumentation_{stable}.html"],
        "site/en/docs.html": [f"netmon_dokumentation_{stable}.html"],
        "site/security-audit.html": [
            "Runde&nbsp;13",
            "netmon_security_audit_2026_r13.pdf",
        ],
        "site/en/security-audit.html": [
            "Round 13",
            "netmon_security_audit_2026_r13.pdf",
        ],
    }
    package_paths = {
        "README.md",
        "docs/README.md",
        "docs/CONFIGURATION.md",
        "docs/DEB_PACKAGING_PLAN.md",
        "docs/CHANGELOG.md",
        "packaging/changelog",
        "packaging/netmon.1",
        "packaging/netmon-uninstall.1",
    }
    for relative_path, snippets in required_snippets.items():
        if options.package_only and relative_path not in package_paths:
            continue
        path = ROOT / relative_path
        content = path.read_text(encoding="utf-8")
        for snippet in snippets:
            if snippet not in content:
                errors.append(f"{relative_path}: fehlt {snippet!r}")

    if errors:
        print("Release-Metadaten sind nicht konsistent:")
        for error in errors:
            print(f"- {error}")
        return 1

    scope = "Paket-Metadaten" if options.package_only else "Release-Metadaten"
    print(f"{scope} konsistent: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
