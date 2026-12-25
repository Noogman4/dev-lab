#!/usr/bin/env python3
"""Offline publication gate for NetMon's two production ZIP profiles."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import json
import os
import re
import stat
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from netmon_qt_runtime import check_qt_deb
from netmon_release_source import release_tool_environment
from read_netmon_version import (
    ROOT,
    read_netmon_version,
    website_beta_suite,
    website_package,
    website_payload_version,
)

BUNDLE_NAMES = {
    "site": "netmonroots_public_html.zip",
    "update": "netmonroots_release_update.zip",
}
TEST_MARKER = b"UNSIGNED-TEST-ONLY"
MAX_ZIP_BYTES = 1024 * 1024 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024
MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_MEMBERS = 10_000
MAX_DIRECTORY_BYTES = 8 * 1024 * 1024
SMALL_FILE_BYTES = 256 * 1024
CHUNK_BYTES = 64 * 1024
RELEASE_MANIFEST = "verify/RELEASE-SHA256SUMS"
RELEASE_SIGNATURE = RELEASE_MANIFEST + ".minisig"
MANIFEST_FILES = {RELEASE_MANIFEST, RELEASE_SIGNATURE}


def check_envelope(handle):
    """Release ZIPs have no comments, prefixes, ZIP64 or multi-disk directory."""
    size = os.fstat(handle.fileno()).st_size
    if not 22 <= size <= MAX_ZIP_BYTES:
        raise ValueError("Invalid release ZIP size")
    handle.seek(0)
    if handle.read(4) != b"PK\x03\x04":
        raise ValueError("Release ZIP must not have a prefix")
    handle.seek(size - 22)
    fields = struct.unpack("<4s4H2LH", handle.read(22))
    signature, disk, directory_disk, disk_count, count, length, offset, comment = fields
    if (
        signature != b"PK\x05\x06"
        or disk
        or directory_disk
        or disk_count != count
        or comment
        or count == 65535
        or length == 0xFFFFFFFF
        or offset == 0xFFFFFFFF
        or offset + length != size - 22
        or count > MAX_MEMBERS
        or length > MAX_DIRECTORY_BYTES
    ):
        raise ValueError("Unsupported or excessive release ZIP directory")
    handle.seek(max(0, size - 42))
    if handle.read(4) == b"PK\x06\x07":
        raise ValueError("ZIP64 directory not supported")
    handle.seek(offset)
    remaining, actual = length, 0
    while remaining:
        header = handle.read(min(46, remaining))
        if len(header) != 46 or header[:4] != b"PK\x01\x02":
            raise ValueError("Invalid central directory")
        name, extra, note = struct.unpack_from("<3H", header, 28)
        record = 46 + name + extra + note
        compressed, uncompressed = struct.unpack_from("<2L", header, 20)
        if (
            record > remaining
            or struct.unpack_from("<H", header, 34)[0]
            or 0xFFFFFFFF in (compressed, uncompressed)
            or struct.unpack_from("<L", header, 42)[0] >= offset
        ):
            raise ValueError("Inconsistent release ZIP member")
        handle.seek(name, os.SEEK_CUR)
        extras = handle.read(extra)
        cursor = 0
        while cursor < len(extras):
            if cursor + 4 > len(extras):
                raise ValueError("Truncated ZIP extra field")
            kind, extra_length = struct.unpack_from("<2H", extras, cursor)
            cursor += 4 + extra_length
            if kind == 1 or cursor > len(extras):
                raise ValueError("Unsupported ZIP extra field")
        handle.seek(note, os.SEEK_CUR)
        remaining -= record
        actual += 1
        if actual > MAX_MEMBERS:
            raise ValueError("Too many release ZIP members")
    if actual != count:
        raise ValueError("Inconsistent release ZIP member count")
    handle.seek(0)
    return count


def website_metadata():
    return json.loads((ROOT / "site/latest-version.json").read_bytes())


def expected_files(version, kind, package=None, *, beta_suite=None):
    package = package or f"netmon_{version}_all.deb"
    payloads = {
        package,
        f"docs/netmon_dokumentation_{version}.pdf",
        f"docs/netmon_dokumentation_{version}.html",
    }
    files = {
        "products.css",
        "packages/SHA256SUMS",
        "packages/secure-browser-amd64.deb",
        "packages/linux-command-reader-amd64.deb",
        "packages/netmon-radio-amd64.deb",
        "videos/netmonroots.mp4",
        "videos/netmonroots.jpg",
        "videos/netmonroots-de.vtt",
        "videos/secure-browser.mp4",
        "videos/secure-browser.jpg",
        "videos/linux-command-reader.mp4",
        "videos/linux-command-reader.jpg",
        "videos/netmon-radio.mp4",
        "videos/netmon-radio.jpg",
        "videos/netmon-radio-de.vtt",
        "docs/NETMON-RADIO-STANDALONE.md",
        "docs/SECURE-BROWSER-STANDALONE.md",
        "latest-version.json",
        "downloads.html",
        "docs.html",
        "download-config.php",
        "security-audit.html",
        "security-audit-r12.html",
        "security-audit-r14.html",
        "security-audit-radio-standalone.html",
        "security-audit-reader-standalone.html",
        "security-audit-secure-browser-standalone.html",
        "security-audit-r13.html",
        "security-audit-r10.html",
        "netmon_security_audit_2026.pdf",
        "netmon_security_audit_2026_r11.pdf",
        "netmon_security_audit_2026_r12.pdf",
        "netmon_security_audit_2026_r13.pdf",
        "en/downloads.html",
        "en/docs.html",
        "en/security-audit.html",
        "dist/SHA256SUMS",
        "dist/SHA256SUMS.minisig",
        "verify/netmonroots.minisign.pub",
        "verify/verify_netmon_signature.sh",
        "verify/verify_netmon_download.sh",
        *MANIFEST_FILES,
        *(f"dist/{name}" for name in payloads),
    }
    if beta_suite:
        files.add(f"packages/{beta_suite}")
    if kind == "site":
        files.update(
            {
                "index.html",
                "aktuelles.html",
                "changelog.html",
                "download1.html",
                "tour.html",
                "legal.html",
                "impressum.html",
                "styles.css",
                "theme-bright.css",
                "theme-dark.css",
                "app.js",
                "christmas.css",
                "christmas.js",
                "christmas.svg",
                "atlasaudio-merry-christmas-617590.mp3",
                "robots.txt",
                "sitemap.xml",
                "favicon.png",
                "bannericon.png",
                ".htaccess",
                "download.php",
                "download-lib.php",
                "download-stats.php",
                "data/.htaccess",
                "LICENSE.txt",
                "THIRD_PARTY_NOTICES.md",
                "en/index.html",
                "en/updates.html",
                "en/changelog.html",
                "en/download1.html",
                "en/tour.html",
                "en/legal.html",
                "en/impressum.html",
                "tools/netmon.png",
                "tools/netmon-radio.png",
                "docs/CHANGELOG.md",
                *(f"security-audit-r{number}.html" for number in range(2, 11)),
                *(
                    f"netmon_security_audit_2026_r{number}.pdf"
                    for number in range(2, 13)
                ),
                *(
                    f"screenshots/{name}.png"
                    for name in (
                        "netmon-status-header-tour",
                        "netmon-dns-selection-tour",
                        "netmon-security-firewall-tour",
                        "netmon-roots-baseline-guard-tour",
                        "netmon-linux-help-glossary-tour",
                        "netmon-download-scan-tour",
                        "netmon-radio-projectm-tour",
                        "netmon-system-monitor-insight",
                        "netmon-clamav-insight",
                        "netmon-logs-diagnostics-insight",
                        "netmon-theme-studio-insight",
                        "netmon-table-details-insight",
                        "netmon-guided-actions-insight",
                    )
                ),
            }
        )
    return files, payloads


def directory_hashes(directory, required, *, suite_copies=None):
    """Hash an exact upload tree; never accept links or special files."""
    directories = {""} | {
        "/".join(name.split("/")[:depth])
        for name in required
        for depth in range(1, len(name.split("/")))
    }
    hashes, total = {}, 0

    def visit(path, relative):
        nonlocal total
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            if relative not in directories:
                raise ValueError("Unexpected upload directory")
            for child in sorted(path.iterdir()):
                visit(child, f"{relative}/{child.name}".lstrip("/"))
        elif stat.S_ISREG(mode) and relative in required:
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    raise ValueError("Upload member must be a regular file")
                digest, actual = hashlib.sha256(), 0
                target = (suite_copies or {}).get(relative)
                with target.open("xb") if target else nullcontext() as copy:
                    while chunk := source.read(CHUNK_BYTES):
                        actual += len(chunk)
                        total += len(chunk)
                        if actual > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
                            raise ValueError("Upload content byte budget exceeded")
                        digest.update(chunk)
                        if copy is not None:
                            copy.write(chunk)
                hashes[relative] = digest.hexdigest()
        else:
            raise ValueError("Unexpected or unsafe upload member")

    visit(directory, "")
    if hashes.keys() != required:
        raise ValueError("Missing expected upload files")
    return hashes


def check_release_deb(hashes, package, expected_sha256):
    """Bind production manifests and ZIPs to the digest approved at staging."""
    if expected_sha256 is not None and (
        not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)
        or hashes[f"dist/{package}"] != expected_sha256
    ):
        raise ValueError("DEB differs from receipt-approved SHA-256")


def check_channel_payloads(hashes, version, package):
    """Match both channels against the authenticated inputs of this checkout."""
    if version != read_netmon_version():
        archive = ROOT / "packaging/stable" / version
        _, payloads = expected_files(version, "site", package)
        for name in ("SHA256SUMS", "SHA256SUMS.minisig"):
            if (
                hashes[f"dist/{name}"]
                != hashlib.sha256((archive / name).read_bytes()).hexdigest()
            ):
                raise ValueError(f"Stable release {name} has changed")
        check_sums(
            (archive / "SHA256SUMS").read_bytes(),
            {name: hashes[f"dist/{name}"] for name in payloads},
        )
    package_hashes = {
        name.removeprefix("packages/"): digest
        for name, digest in hashes.items()
        if name.startswith("packages/") and name.endswith(".deb")
    }
    sums = (ROOT / "packaging/standalone-downloads.sha256").read_bytes()
    if hashlib.sha256(sums).hexdigest() != hashes["packages/SHA256SUMS"]:
        raise ValueError("Product checksums have changed")
    standalone = {
        "linux-command-reader-amd64.deb": "dist/standalone-system/reader-candidates/reader-2-gfa9d650",
        "secure-browser-amd64.deb": "dist/standalone-system/reader-candidates/reader-2-gfa9d650",
        "netmon-radio-amd64.deb": "dist/radio-website/radio14",
    }
    check_sums(sums, {name: package_hashes[name] for name in standalone})
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    for name, digest in package_hashes.items():
        directory = standalone.get(name, "site/packages")
        if f"{digest}  {directory}/{name}" not in pins:
            raise ValueError(f"Unpinned package: {name}")


def release_layout(kind):
    latest = website_metadata()
    app = read_netmon_version()
    version = website_payload_version(latest, app)
    package = website_package(latest, app)
    beta_suite = website_beta_suite(latest, app)
    required, payloads = expected_files(version, kind, package, beta_suite=beta_suite)
    suites = set()
    if package.endswith("_amd64.deb"):
        suites.add(f"dist/{package}")
    if beta_suite:
        suites.add(f"packages/{beta_suite}")
    return version, package, required, payloads, suites


def write_manifest(directory, kind, release_deb_sha256=None):
    version, package, required, _, suites = release_layout(kind)
    # Inspect the very bytes hashed for the manifest before it can be signed.
    with tempfile.TemporaryDirectory(prefix="netmon-suite-check-") as temp:
        copies = {name: Path(temp) / Path(name).name for name in suites}
        hashes = directory_hashes(
            directory, required - MANIFEST_FILES, suite_copies=copies
        )
        check_release_deb(hashes, package, release_deb_sha256)
        check_channel_payloads(hashes, version, package)
        for copy in copies.values():
            check_qt_deb(copy, "netmon")
    message = "".join(f"{hashes[name]}  {name}\n" for name in sorted(hashes))
    if len(message.encode("ascii")) > SMALL_FILE_BYTES:
        raise ValueError("Release manifest byte budget exceeded")
    (directory / RELEASE_MANIFEST).write_text(message, encoding="ascii")


def check_sums(message, expected):
    sums = {}
    for line in message.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match or match[2] in sums:
            raise ValueError("Invalid or duplicate checksum entry")
        sums[match[2]] = match[1]
    if sums != expected:
        raise ValueError("Release checksums or member set mismatch")


def verify_bundle(
    path, kind, upload_directory=None, release_deb_sha256=None, *, materialize=None
):
    if path.name != BUNDLE_NAMES[kind]:
        raise ValueError("Not a production bundle filename")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with (
        os.fdopen(descriptor, "rb") as handle,
        tempfile.TemporaryDirectory(prefix="netmon-suite-verify-") as temporary_suites,
    ):
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("Release ZIP must be a regular file")
        count = check_envelope(handle)
        version, package, required, payloads, suites = release_layout(kind)
        suite_root = (
            materialize / "public_html" if materialize else Path(temporary_suites)
        )
        directories = {""} | {
            "/".join(name.split("/")[:depth])
            for name in required
            for depth in range(1, len(name.split("/")))
        }
        contents, hashes, seen = {}, {}, set()
        total = 0
        with zipfile.ZipFile(handle) as archive:
            if len(archive.infolist()) != count:
                raise ValueError("ZIP parser directory mismatch")
            for member in archive.infolist():
                name = member.orig_filename
                parts = name.rstrip("/").split("/")
                if (
                    not name
                    or name != member.filename
                    or "\\" in name
                    or ":" in name
                    or len(name) > 1024
                    or len(parts) > 32
                    or parts[0] != "public_html"
                    or (len(parts) == 1 and not member.is_dir())
                    or any(part in {"", ".", ".."} for part in parts)
                    or TEST_MARKER.lower() in name.lower().encode("utf-8")
                    or TEST_MARKER in member.comment
                    or TEST_MARKER in member.extra
                ):
                    raise ValueError("Test identity or unsafe release path")
                key = name.rstrip("/").casefold()
                if key in seen:
                    raise ValueError("Duplicate release path")
                seen.add(key)
                mode = stat.S_IFMT(member.external_attr >> 16)
                if (
                    mode not in {0, stat.S_IFREG, stat.S_IFDIR}
                    or (mode == stat.S_IFDIR and not member.is_dir())
                    or (mode == stat.S_IFREG and member.is_dir())
                    or member.flag_bits & 1
                    or member.compress_type
                    not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                    or member.file_size > MAX_FILE_BYTES
                    or (member.is_dir() and member.file_size)
                ):
                    raise ValueError("Unsupported release member")
                relative = "/".join(parts[1:])
                if member.is_dir():
                    if relative not in directories:
                        raise ValueError("Unexpected release directory")
                    continue
                if relative not in required:
                    raise ValueError("Unexpected production file")
                digest, chunks, tail, actual = hashlib.sha256(), [], b"", 0
                small = relative in {
                    "dist/SHA256SUMS",
                    "dist/SHA256SUMS.minisig",
                    "verify/netmonroots.minisign.pub",
                    "latest-version.json",
                    *MANIFEST_FILES,
                }
                destination = None
                if materialize is not None:
                    destination = materialize / "public_html" / relative
                elif relative in suites:
                    destination = suite_root / relative
                if destination is not None:
                    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with (
                    archive.open(member) as source,
                    destination.open("xb") if destination else nullcontext() as output,
                ):
                    while chunk := source.read(CHUNK_BYTES):
                        actual += len(chunk)
                        total += len(chunk)
                        if (
                            actual > MAX_FILE_BYTES
                            or total > MAX_TOTAL_BYTES
                            or (small and actual > SMALL_FILE_BYTES)
                        ):
                            raise ValueError("Release content byte budget exceeded")
                        if TEST_MARKER in tail + chunk:
                            raise ValueError(
                                "Unsigned test marker inside production bundle"
                            )
                        tail = chunk[-(len(TEST_MARKER) - 1) :]
                        digest.update(chunk)
                        if output is not None:
                            output.write(chunk)
                        if small:
                            chunks.append(chunk)
                if actual != member.file_size:
                    raise ValueError("Release member size mismatch")
                hashes[relative] = digest.hexdigest()
                if small:
                    contents[relative] = b"".join(chunks)
        if not required <= hashes.keys():
            raise ValueError("Missing expected production files")
        check_release_deb(hashes, package, release_deb_sha256)
        check_channel_payloads(hashes, version, package)
        for script in ("verify_netmon_signature.sh", "verify_netmon_download.sh"):
            trusted = hashlib.sha256(
                (ROOT / "scripts" / script).read_bytes()
            ).hexdigest()
            if hashes[f"verify/{script}"] != trusted:
                raise ValueError("Bundled verifier differs from the trusted checkout")
        if {name for name in hashes if name.startswith("dist/")} != {
            f"dist/{name}" for name in payloads
        } | {"dist/SHA256SUMS", "dist/SHA256SUMS.minisig"}:
            raise ValueError("Unexpected release payload identity")
        latest = json.loads(contents["latest-version.json"])
        if latest != website_metadata():
            raise ValueError("Release version mismatch")
        with tempfile.TemporaryDirectory(prefix="netmon-release-verify-") as temporary:
            target = Path(temporary)
            for relative, filename in [
                ("dist/SHA256SUMS", "SHA256SUMS"),
                ("dist/SHA256SUMS.minisig", "SHA256SUMS.minisig"),
                ("verify/netmonroots.minisign.pub", "key.pub"),
                (RELEASE_MANIFEST, "RELEASE-SHA256SUMS"),
                (RELEASE_SIGNATURE, "RELEASE-SHA256SUMS.minisig"),
            ]:
                (target / filename).write_bytes(contents[relative])
            for manifest in ("SHA256SUMS", "RELEASE-SHA256SUMS"):
                subprocess.run(
                    [
                        "/usr/bin/bash",
                        "-p",
                        str(ROOT / "scripts/verify_netmon_signature.sh"),
                        str(target / "key.pub"),
                        str(target / (manifest + ".minisig")),
                        str(target / manifest),
                    ],
                    check=True,
                    env=release_tool_environment(),
                    timeout=30,
                )
        check_sums(
            contents["dist/SHA256SUMS"],
            {name: hashes[f"dist/{name}"] for name in payloads},
        )
        # Only the manifest and its own signature are excluded (self-reference).
        # The pinned key authenticates the manifest; its exact set binds every
        # other deployable byte, including the original download signature.
        check_sums(
            contents[RELEASE_MANIFEST],
            {
                name: digest
                for name, digest in hashes.items()
                if name not in MANIFEST_FILES
            },
        )
        # Only inspect package contents after both ZIP manifests authenticate.
        for relative in suites:
            check_qt_deb(suite_root / relative, "netmon")
        if (
            upload_directory is not None
            and directory_hashes(upload_directory, required) != hashes
        ):
            raise ValueError("Upload directory differs from authenticated ZIP")
        handle.seek(0)
        if materialize is None:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        else:
            # Copy from the same open ZIP used above. A later change to the
            # workspace archive cannot change the independent promoted copy.
            copied, checksum = 0, hashlib.sha256()
            with (materialize / path.name).open("xb") as output:
                while chunk := handle.read(CHUNK_BYTES):
                    copied += len(chunk)
                    if copied > before.st_size:
                        raise ValueError("Release ZIP grew during verification")
                    output.write(chunk)
                    checksum.update(chunk)
            digest = checksum.hexdigest()
        after = os.fstat(handle.fileno())
        current = path.lstat()
        if (current.st_dev, current.st_ino) != (before.st_dev, before.st_ino):
            raise ValueError("Release ZIP path replaced during verification")
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_size,
            after.st_mtime_ns,
            after.st_ctime_ns,
        ):
            raise ValueError("Release ZIP changed during verification")
        if materialize is not None:
            public = materialize / "public_html"
            for relative in required:
                executable = relative in {
                    "verify/verify_netmon_signature.sh",
                    "verify/verify_netmon_download.sh",
                }
                (public / relative).chmod(0o755 if executable else 0o644)
            for relative in directories:
                (public / relative).chmod(0o755)
            if directory_hashes(public, required) != hashes:
                raise ValueError("Reconstructed upload differs from authenticated ZIP")
    return digest


def promote_bundle(path, kind, output, upload_directory=None, release_deb_sha256=None):
    """Publish a fresh ZIP-derived tree, never the previously checked workspace."""
    if output.exists() or output.is_symlink():
        raise ValueError("Production target already exists")
    with tempfile.TemporaryDirectory(
        prefix=".verified-release-", dir=path.parent
    ) as work:
        candidate = Path(work)
        digest = verify_bundle(
            path,
            kind,
            upload_directory,
            release_deb_sha256,
            materialize=candidate,
        )
        if output.exists() or output.is_symlink():
            raise ValueError("Production target appeared during verification")
        # Same-filesystem rename only; never fall back to a partially copied
        # production directory. No external command runs between check and use.
        os.rename(candidate, output)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--kind", choices=BUNDLE_NAMES, required=True)
    parser.add_argument(
        "--release-deb-sha256",
        help="Require the DEB digest approved by the build's release receipt check",
    )
    parser.add_argument(
        "--write-manifest",
        action="store_true",
        help="Generate the unsigned full-member manifest in the given staging directory",
    )
    parser.add_argument(
        "--upload-directory",
        type=Path,
        help="Also require this upload directory to match the authenticated ZIP",
    )
    parser.add_argument(
        "--promote-to",
        type=Path,
        help="Atomically publish an independent ZIP copy and its authenticated upload tree",
    )
    args = parser.parse_args()
    try:
        if args.write_manifest:
            if args.upload_directory is not None or args.promote_to is not None:
                raise ValueError("Manifest creation cannot verify an upload directory")
            write_manifest(args.bundle, args.kind, args.release_deb_sha256)
            return 0
        if args.promote_to is not None:
            digest = promote_bundle(
                args.bundle,
                args.kind,
                args.promote_to,
                args.upload_directory,
                args.release_deb_sha256,
            )
        else:
            digest = verify_bundle(
                args.bundle, args.kind, args.upload_directory, args.release_deb_sha256
            )
    except (
        OSError,
        ValueError,
        RuntimeError,
        zipfile.BadZipFile,
        subprocess.SubprocessError,
    ) as exc:
        parser.exit(1, f"Release rejected: {exc}\n")
    print(f"Production bundle verified (SHA-256): {digest}  {args.bundle.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
