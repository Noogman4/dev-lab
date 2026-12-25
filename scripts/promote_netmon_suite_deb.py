#!/usr/bin/env python3
"""Build the stable amd64 release from the pinned, audited 1.1.26 payload."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_netmon_browser_runtime_deb import BUNDLED_ESR, extract_runtime
from build_netmon_secure_browser_deb import (
    install_secure_browser_icon,
    stage_profile_launcher_migration,
)
from build_netmon_standalone_download_debs import (
    COMPONENT_DIR,
    PACKAGES,
    component_docs,
    digest,
)
from netmon_appstream import stage_catalog
from netmon_browser_apparmor_packaging import (
    LAUNCHER_PATH,
    LIFECYCLE_PATH,
    PROFILE_PATH,
    stage_browser_apparmor,
    stage_secure_browser_apparmor,
)
from netmon_qt_runtime import check_qt_deb, check_qt_runtime
from netmon_radio_apparmor_packaging import check_radio_apparmor, stage_radio_apparmor
from netmon_reader_runtime import MANIFEST, READER, check_payload, load_inventory
from read_netmon_version import (
    ROOT,
    compare_release_versions,
    is_prerelease,
    is_release_version,
    read_netmon_version,
)

SUITE_SOURCE = "dist/netmon-audit-1.1.26-3cc275d5/netmon_1.1.26_amd64.deb"
SUITE_VERSION = "1.1.26"
SUITE_APP_VERSION = SUITE_VERSION
# Several builds carry this same Debian version. Only this one was audited.
SUITE_SHA256 = "3cc275d553aee6f6ca57dccf91c6efc3bf848d12a01eae145efb11891b49f0f0"
STARTUP_SPLASH = "tools/netmon_roots_wurzelleuchten.gif"
CONTAINER_BUILDER = "tools/secure_browser_manager/browser_container_builder.py"
CONTAINER_EXAMPLE = "tools/secure_browser_manager/containers.example.json"
RUNTIME_UPDATES = (
    "app.py",
    "main.py",
    "core/browser_domains.py",
    "core/mozilla_esr_apt.py",
    "core/nm_ownership.py",
    "core/projectm_frontend.py",
    "core/projectm_import_plan.py",
    "core/projectm_pack_files.py",
    "core/projectm_pixels.py",
    "core/radio_sandbox.py",
    "core/privileged_config.py",
    "core/release_version.py",
    "core/state.py",
    "core/support_bundle.py",
    "core/system_files.py",
    "core/ufw_snapshot.py",
    "core/user_backup.py",
    "features/chad_controller.py",
    "features/radio_controller.py",
    "features/repository_guard_controller.py",
    "features/roots_baseline_guard_controller.py",
    "features/security_monitoring_controller/_core.py",
    "features/security_monitoring_controller/_scanning.py",
    "features/vpn_controller.py",
    "features/web_browser_downloads.py",
    "features/web_browser_launcher.py",
    "features/web_browser_updates.py",
    "lang/de.json",
    "lang/en.json",
    "modules/secure_browser/browser_audio.py",
    "modules/secure_browser/container_launcher.py",
    "modules/secure_browser/manager.py",
    "modules/secure_browser/network_policy.py",
    "modules/secure_browser/service.py",
    "modules/secure_browser/sandbox.py",
    "modules/secure_browser/security_key.py",
    "modules/secure_browser/session.py",
    "modules/secure_browser/ui.py",
    "netmon_projectm_sidecar.py",
    "netmon_radio_app.py",
    "netmon_radio_core.py",
    "services/ai_online_service.py",
    "services/hdd_mount_service.py",
    "services/networkmanager_connectivity.py",
    "services/repository_guard_service.py",
    "ui/assets/netmon-roots-browser.png",
    "ui/assets/secure-browser.png",
    "ui/radio_preset_progress.py",
    "ui/settings_sync.py",
    "ui/tabs/download_scan_tab.py",
    "ui/tabs/settings_browser.py",
    "ui/tabs/settings_connectivity.py",
    "ui/tabs/settings_tab.py",
)


def checked_source(workdir=None):
    source = ROOT / SUITE_SOURCE
    if source.resolve(strict=True) != source or not source.is_file():
        raise ValueError("Unsichere Baugrundlage für NetMon 1.1.26")
    if workdir is not None:
        source = Path(shutil.copyfile(source, workdir / "basis.deb"))
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    if digest(source) != SUITE_SHA256 or f"{SUITE_SHA256}  {SUITE_SOURCE}" not in pins:
        raise ValueError("Baugrundlage weicht vom geprüften NetMon 1.1.26 ab")
    fields = subprocess.check_output(
        ["dpkg-deb", "-f", str(source), "Package", "Version", "Architecture"],
        text=True,
    ).splitlines()
    if fields != [
        "Package: netmon",
        f"Version: {SUITE_VERSION}",
        "Architecture: amd64",
    ]:
        raise ValueError("Unerwartetes 1.1.26-Quellpaket")
    return source


def write_gzip(destination, source):
    destination.write_bytes(gzip.compress(source.read_bytes(), mtime=0))
    destination.chmod(0o644)


def stage_release_files(stage, version):
    app_root = stage / "usr/lib/netmon"
    constants = app_root / "netmon/config/constants.py"
    if read_netmon_version(constants) != SUITE_APP_VERSION:
        raise ValueError("Unerwartete App-Version im 1.1.26-Quellpaket")
    updated, count = re.subn(
        r'^NETMON_APP_VERSION = "[^"]+"$',
        f'NETMON_APP_VERSION = "{version}"',
        constants.read_text(),
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("App-Version ist nicht eindeutig")
    constants.write_text(updated)
    guide = app_root / "docs/USER_GUIDE.md"
    shutil.copyfile(ROOT / "docs/USER_GUIDE.md", guide)
    published = stage / "usr/share/doc/netmon"
    for extension in ("html", "pdf"):
        (published / f"netmon_dokumentation_{SUITE_APP_VERSION}.{extension}").unlink()
        name = f"netmon_dokumentation_{version}.{extension}"
        shutil.copyfile(ROOT / "dist/docs" / name, published / name)
        (published / name).chmod(0o644)
    write_gzip(published / "changelog.gz", ROOT / "packaging/changelog")
    write_gzip(stage / "usr/share/man/man1/netmon.1.gz", ROOT / "packaging/netmon.1")


def stage_desktop_catalog(stage):
    share = stage / "usr/share"
    metainfo = share / "metainfo/com.netmonroots.NetMon.metainfo.xml"
    legacy = metainfo.with_name("netmon.metainfo.xml")
    if legacy.is_file():
        legacy.rename(metainfo)
    stage_catalog(share, metainfo, "netmon", "netmon")


def stage_esr_policy(stage):
    policy = "com.netmonroots.NetMon.firefox-esr.policy"
    actions = stage / "usr/share/polkit-1/actions"
    actions.mkdir(parents=True, exist_ok=True)
    actions.parent.chmod(0o755)
    actions.chmod(0o755)
    shutil.copyfile(ROOT / "packaging" / policy, actions / policy)
    (actions / policy).chmod(0o644)


def stage_components(stage):
    """Replace each runtime and its documentation from the same pinned DEB."""
    pins = (ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    versions = {}
    inputs = {}
    for filename, package, launcher, runtime, _ in PACKAGES:
        relative = f"{COMPONENT_DIR}/{filename}"
        with TemporaryDirectory(dir=stage.parent) as directory:
            # Use the same private copy for hashing, inspection and extraction.
            base = Path(directory)
            source = base / filename
            shutil.copyfile(ROOT / relative, source)
            inputs[relative] = digest(source)
            if f"{inputs[relative]}  {relative}" not in pins:
                raise ValueError(f"Ungültige Paketprüfsumme: {filename}")
            fields = subprocess.check_output(
                ["dpkg-deb", "-f", source, "Package", "Architecture", "Version"],
                text=True,
            ).splitlines()
            if (
                len(fields) != 3
                or fields[:2] != [f"Package: {package}", "Architecture: amd64"]
                or not fields[2].startswith("Version: ")
            ):
                raise ValueError(f"Unerwartete Paketidentität: {filename}")
            versions[package] = fields[2].removeprefix("Version: ")
            payload = base / "payload"
            subprocess.run(["dpkg-deb", "--extract", source, payload], check=True)
            docs = component_docs(payload, package)
            check_qt_runtime(payload, package)
            binary = Path("usr/bin") / launcher
            if (payload / binary).is_symlink():
                if (payload / binary).readlink() != (stage / binary).readlink():
                    raise ValueError(f"Abweichender Starter: {launcher}")
            else:
                if (stage / binary).is_symlink():
                    raise ValueError(f"Abweichender Starter: {launcher}")
                shutil.copyfile(payload / binary, stage / binary)
            shutil.rmtree(stage / runtime)
            (payload / runtime).rename(stage / runtime)
            old_docs = stage / docs.relative_to(payload)
            shutil.rmtree(old_docs)
            docs.rename(old_docs)
    marker = stage / (
        "usr/lib/netmon-secure-browser/runtime/lib/python3.12/site-packages/"
        "secure_browser/resources/netmon-managed-runtime"
    )
    marker.write_text("NetMonRoots\n", encoding="utf-8")
    marker.chmod(0o644)
    return versions, inputs


def stage_browser_tools(stage):
    for relative, mode in ((CONTAINER_BUILDER, 0o755), (CONTAINER_EXAMPLE, 0o644)):
        target = stage / "usr/lib/netmon" / relative
        shutil.copyfile(ROOT / relative, target)
        target.chmod(mode)


def stage_runtime_updates(stage):
    source = ROOT / "netmon"
    runtime = stage / "usr/lib/netmon/netmon"
    for relative in RUNTIME_UPDATES:
        target = runtime / relative
        shutil.copyfile(source / relative, target)
        target.chmod(
            0o755 if relative in {"app.py", "core/mozilla_esr_apt.py"} else 0o644
        )
    stage_browser_tools(stage)
    splash = runtime.parent / STARTUP_SPLASH
    shutil.copyfile(ROOT / STARTUP_SPLASH, splash)
    splash.chmod(0o644)

    launcher = stage / "usr/bin/netmon"
    shutil.copyfile(ROOT / "packaging/netmon", launcher)
    launcher.chmod(0o755)
    stage_esr_policy(stage)
    stage_browser_apparmor(stage)

    install_secure_browser_icon(stage, stage / "usr/lib/netmon-secure-browser")

    firefox = stage / "opt/netmon-web-browser/firefox"
    with TemporaryDirectory(prefix="verified-esr-", dir=stage.parent) as directory:
        updated = extract_runtime(
            ROOT / "dist/netmon-firefox-esr" / BUNDLED_ESR,
            BUNDLED_ESR,
            Path(directory),
        )
        shutil.rmtree(firefox)
        updated.rename(firefox)

    # Both renderers must use the same preset limits as the committed frontend.
    builder = ROOT / "scripts/build_projectm_pcm.py"
    for flags in ([], ["--gpu"]):
        subprocess.run([sys.executable, "-I", str(builder), *flags], check=True)
    native = "native/projectm_pcm"
    for relative in (
        "pcm_renderer.cpp",
        "build/build.json",
        "build/egl-build.json",
        "build/pcm-renderer",
        "build/egl-renderer",
    ):
        target = runtime / native / relative
        shutil.copyfile(source / native / relative, target)
        target.chmod(0o755 if relative.endswith("-renderer") else 0o644)


def record_browser_build_inputs(stage, suite_source, components, secure_browser_policy):
    """Bind the browser-related source overlays and the pinned base to the DEB."""

    provenance = ROOT / "packaging/component-sources.json"
    sources = json.loads(provenance.read_text())
    for filename, package, *_ in PACKAGES:
        if sources[package]["sha256"] != components[f"{COMPONENT_DIR}/{filename}"]:
            raise ValueError(f"Abweichender Quellnachweis für {package}")
    installed = stage / "usr/share/doc/netmon/component-sources.json"
    inventory = load_inventory()
    check_payload(stage / "opt" / READER / "_internal", inventory)
    runtime = installed.with_name("reader-runtime.json")
    shutil.copyfile(ROOT / MANIFEST, runtime)
    runtime.chmod(0o644)
    if digest(runtime) != sources[READER]["runtime_sha256"]:
        raise ValueError("Reader-Herkunftsnachweis hat sich geändert")
    installed.write_text(json.dumps(sources, sort_keys=True, indent=2) + "\n")
    installed.chmod(0o644)
    inputs = {
        **components,
        "packaging/component-sources.json": digest(installed),
        MANIFEST: digest(runtime),
        CONTAINER_BUILDER: digest(stage / "usr/lib/netmon" / CONTAINER_BUILDER),
        CONTAINER_EXAMPLE: digest(stage / "usr/lib/netmon" / CONTAINER_EXAMPLE),
        SUITE_SOURCE: digest(suite_source),
        STARTUP_SPLASH: digest(stage / "usr/lib/netmon" / STARTUP_SPLASH),
        "packaging/netmon": digest(stage / "usr/bin/netmon"),
        "packaging/netmon-browser.apparmor": digest(stage / PROFILE_PATH),
        "packaging/netmon-browser-apparmor.sh": digest(stage / LIFECYCLE_PATH),
        "packaging/netmon-browser-bwrap": digest(stage / LAUNCHER_PATH),
        **{name: digest(path) for name, path in secure_browser_policy.items()},
        "packaging/com.netmonroots.NetMon.firefox-esr.policy": digest(
            stage
            / "usr/share/polkit-1/actions/com.netmonroots.NetMon.firefox-esr.policy"
        ),
        **{
            f"netmon/{relative}": digest(stage / "usr/lib/netmon/netmon" / relative)
            for relative in RUNTIME_UPDATES
        },
    }
    manifest = stage / "usr/share/doc/netmon/browser-build-inputs.json"
    manifest.write_text(json.dumps(inputs, sort_keys=True, indent=2) + "\n")
    manifest.chmod(0o644)


def update_control(stage, version, previous_version=SUITE_VERSION, *, components=None):
    control = stage / "DEBIAN/control"
    new, count = re.subn(
        rf"^Version: {re.escape(previous_version)}$",
        f"Version: {version}",
        control.read_text(),
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError("DEB-Version ist nicht eindeutig")
    new = re.sub(
        r"(?m)^Recommends: (.+)$",
        lambda line: (
            line[0]
            if "pkexec | policykit-1" in line[1]
            else f"{line[0]}, pkexec | policykit-1"
        ),
        new,
    )
    new = re.sub(
        r"(?m)^(Provides|Replaces): .+$",
        lambda line: re.sub(
            r"netmon-web-browser-runtime \((?:=|<=) [^)]+\)",
            f"netmon-web-browser-runtime "
            f"({'=' if line[1] == 'Provides' else '<='} {BUNDLED_ESR}+netmon1)",
            line[0],
        ),
        new,
    )
    for package, component_version in (components or {}).items():
        for field, operator in (("Provides", "="), ("Replaces", "<=")):
            new, count = re.subn(
                rf"(?m)^({field}: .*?\b{re.escape(package)} \(){operator} [^)]+\)",
                lambda match: f"{match[1]}{operator} {component_version})",
                new,
            )
            if count != 1:
                raise ValueError(f"Fehlender Eintrag für {package} in {field}")
    total = 0
    checksums = []
    for path in sorted(stage.rglob("*")):
        if path.is_relative_to(control.parent):
            continue
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            path.chmod(0o755)
            continue
        if not stat.S_ISREG(info.st_mode):
            continue
        if stat.S_IMODE(info.st_mode) not in {0o644, 0o755}:
            raise ValueError(f"Unerwartete Paketdateirechte: {path.relative_to(stage)}")
        total += info.st_size
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "md5").hexdigest()
        checksums.append(f"{digest}  {path.relative_to(stage)}\n")
    (control.parent / "md5sums").write_text("".join(checksums))
    control.write_text(
        re.sub(
            r"^Installed-Size: [0-9]+$",
            f"Installed-Size: {(total + 1023) // 1024}",
            new,
            flags=re.MULTILINE,
        )
    )


def build(output, *, test_version=None):
    version = read_netmon_version()
    if not is_release_version(version) or is_prerelease(version):
        raise ValueError("Die Suite benötigt eine Finalversion")
    if test_version is not None and not re.fullmatch(
        re.escape(version) + r"\+sb[0-9]{2}test[1-9][0-9]*", test_version
    ):
        raise ValueError("Ungültige SB-Prüfversion")
    package_version = test_version or version
    if (
        output.name != f"netmon_{package_version}_amd64.deb"
        or output.exists()
        or output.is_symlink()
    ):
        raise ValueError("Ausgabedatei ist vorhanden oder falsch benannt")
    if compare_release_versions(version, SUITE_VERSION) <= 0:
        raise ValueError("Die Zielversion muss höher als die Baugrundlage sein")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="netmon-final-suite-", dir=output.parent) as temp:
        source = checked_source(Path(temp))
        stage = Path(temp) / "stage"
        subprocess.run(
            ["dpkg-deb", "--raw-extract", str(source), str(stage)], check=True
        )
        versions, inputs = stage_components(stage)
        stage_runtime_updates(stage)
        secure_browser_policy = stage_secure_browser_apparmor(
            stage, "usr/lib/netmon-secure-browser"
        )
        stage_profile_launcher_migration(stage, "usr/lib/netmon-secure-browser")
        stage_radio_apparmor(stage)
        check_radio_apparmor(stage)
        stage_release_files(stage, version)
        stage_desktop_catalog(stage)
        record_browser_build_inputs(stage, source, inputs, secure_browser_policy)
        update_control(stage, package_version, components=versions)
        result = Path(temp) / output.name
        subprocess.run(
            [
                "dpkg-deb",
                "--threads-max=2",
                "--root-owner-group",
                "--build",
                str(stage),
                str(result),
            ],
            check=True,
        )
        check_qt_deb(result, "netmon")
        output.hardlink_to(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-version")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.output, test_version=args.test_version)
    print(args.output)
