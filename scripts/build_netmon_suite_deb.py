#!/usr/bin/env python3
"""Assemble the local NetMon amd64 suite from the checked beta packages."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .netmon_browser_apparmor_packaging import stage_secure_browser_apparmor
else:
    from netmon_browser_apparmor_packaging import stage_secure_browser_apparmor

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.1.22~beta4+projectm1+suite17"
CHAD_ACCOUNT_DEPENDS = (
    "python3-gi, gir1.2-secret-1, python3-jwt, python3-cryptography, xdg-utils"
)
BASE = (
    "netmon_1.1.22~beta4+projectm1+modules4_amd64.deb",
    "3e5745164ec7283c6c28dd39624828bfc4d979d9f41ed1cba80f53225363dc15",
)
READER = (
    "netmon-linux-reader_0.1.0~dev0+git.20261213.cd61ac2_amd64.deb",
    "f3f53ddb53728fc03428e6a525f559e40f1aaa3d01dae5a4c42a2fe58e4c5975",
)
FIREFOX = (
    "netmon-mint-test-20261122/netmon-web-browser-runtime_153.7.0esr+netmon1_amd64.deb",
    "963fee35d629f025c2d3e7a9a7e19231787b043669edc637d98d79810b7b8b73",
)


def _verified_input(entry):
    relative, expected = entry
    path = ROOT / "dist" / relative
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected input package: {path}")
    return path


def _fields(package):
    metadata = {}
    data = subprocess.check_output(["/usr/bin/dpkg-deb", "-f", str(package)], text=True)
    for line in data.splitlines():
        if line and not line[0].isspace():
            key, _, value = line.partition(":")
            metadata[key] = value.strip()
    return metadata


def _add_payload(package, unpacked, target, expected_name):
    fields = _fields(package)
    if fields["Package"] != expected_name or fields["Architecture"] != "amd64":
        raise ValueError(f"Unexpected identity for {package}")
    subprocess.run(
        ["/usr/bin/dpkg-deb", "--raw-extract", str(package), str(unpacked)], check=True
    )
    control = unpacked / "DEBIAN"
    if any(path.name not in {"control", "md5sums"} for path in control.iterdir()):
        raise ValueError(f"Review maintainer scripts and conffiles in {package}")
    subprocess.run(
        ["/usr/bin/md5sum", "--quiet", "--check", "DEBIAN/md5sums"],
        cwd=unpacked,
        check=True,
    )
    for path in sorted(unpacked.rglob("*")):
        if path.is_relative_to(control):
            continue
        destination = target / path.relative_to(unpacked)
        if path.is_dir() and not path.is_symlink():
            if destination.is_symlink():
                raise ValueError(f"Directory conflicts with link: {destination}")
            destination.mkdir(mode=0o755, exist_ok=True)
            destination.chmod(0o755)
        elif destination.exists() or destination.is_symlink():
            raise ValueError(f"Overlapping package file: {destination}")
        elif path.is_symlink():
            destination.symlink_to(path.readlink())
        elif path.is_file():
            shutil.copyfile(path, destination)
            destination.chmod(path.stat().st_mode & 0o777)
        else:
            raise ValueError(f"Unsupported package member: {path}")
    return fields


def _replace_functions(path, source_path, names, *, class_name=None):
    def functions(source):
        contents = ast.parse(source).body
        if class_name:
            contents = next(
                node.body
                for node in contents
                if isinstance(node, ast.ClassDef) and node.name == class_name
            )
        return {
            node.name: node for node in contents if isinstance(node, ast.FunctionDef)
        }

    original, source = path.read_text(), source_path.read_text()
    original_functions, source_functions = functions(original), functions(source)
    old_lines, new_lines = original.splitlines(keepends=True), source.splitlines(
        keepends=True
    )
    for name in sorted(
        names, key=lambda key: original_functions[key].lineno, reverse=True
    ):
        before, after = original_functions[name], source_functions[name]
        old_lines[before.lineno - 1 : before.end_lineno] = new_lines[
            after.lineno - 1 : after.end_lineno
        ]
    updated = "".join(old_lines)
    ast.parse(updated)
    path.write_text(updated)


def _update_netmon_sources(stage):
    package = stage / "usr/lib/netmon/netmon"
    (package / "core/suite-version").write_text(VERSION + "\n", encoding="ascii")
    splash_name = "tools/netmon_roots_wurzelleuchten.gif"
    splash = stage / "usr/lib/netmon" / splash_name
    shutil.copyfile(ROOT / splash_name, splash)
    splash.chmod(0o644)
    apt_hook_name = "etc/apt/apt.conf.d/89netmon-rkhunter-reference"
    apt_hook = stage / apt_hook_name
    apt_hook.parent.mkdir(parents=True, exist_ok=True)
    for directory in (stage / "etc", stage / "etc/apt", apt_hook.parent):
        directory.chmod(0o755)
    shutil.copyfile(ROOT / "packaging/89netmon-rkhunter-reference", apt_hook)
    apt_hook.chmod(0o644)
    conffiles = stage / "DEBIAN/conffiles"
    recorded = conffiles.read_text().splitlines() if conffiles.exists() else []
    if f"/{apt_hook_name}" not in recorded:
        conffiles.write_text("\n".join([*recorded, f"/{apt_hook_name}", ""]))
        conffiles.chmod(0o644)
    settings = Path("ui/tabs/settings_tab.py")
    _replace_functions(
        package / settings,
        ROOT / "netmon" / settings,
        (
            "build_settings_general_system",
            "build_settings_security",
            "build_settings_standalone_menu",
            "build_settings_backup",
        ),
    )
    security_tabs = Path("ui/tabs/security_tabs.py")
    _replace_functions(
        package / security_tabs,
        ROOT / "netmon" / security_tabs,
        ("build_security_baseline_detail_view",),
    )
    cleanup = Path("ui/tabs/cleanup_assistant_tab.py")
    _replace_functions(
        package / cleanup,
        ROOT / "netmon" / cleanup,
        (
            "__init__",
            "_selected_subtab_key",
            "_restore_active_subtab",
            "_on_subtab_changed",
            "_record_cleanup_history",
        ),
        class_name="CleanupAssistantTab",
    )
    session = Path("modules/secure_browser/session.py")
    _replace_functions(
        package / session,
        ROOT / "netmon" / session,
        ("open",),
        class_name="BrowserSession",
    )
    for relative in (
        "main.py",
        "app.py",
        "core/lifecycle.py",
        "core/nm_ownership.py",
        "core/release_version.py",
        "core/private_state.py",
        "core/privileged_config.py",
        "core/system_files.py",
        "core/user_backup.py",
        "core/standalone_menu.py",
        "core/support_bundle.py",
        "core/ufw_snapshot.py",
        "ui/tabs/standalone_module_tab.py",
        "features/chad_composer.py",
        "features/chad_controller.py",
        "features/chad_markdown.py",
        "features/clamav_controller.py",
        "features/firewall_controller.py",
        "features/hdd_controller.py",
        "features/process_guard_controller.py",
        "features/repository_guard_controller.py",
        "features/vpn_controller.py",
        "features/roots_baseline_guard_controller.py",
        "features/security_audit_controller.py",
        "features/security_monitoring_controller/_core.py",
        "features/security_monitoring_controller/_scanning.py",
        "features/terminal_dock.py",
        "features/web_browser_launcher.py",
        "core/chad_models.py",
        "core/log_redaction.py",
        "core/package_residue.py",
        "core/rkhunter_apt_reference.py",
        "services/ai_online_service.py",
        "services/chad_account.py",
        "services/chad_account_helper.py",
        "services/chad_tab_profiles.py",
        "services/netmon_help.py",
        "services/hdd_mount_service.py",
        "services/networkmanager_connectivity.py",
        "services/repository_guard_service.py",
        "services/rkhunter_analysis_service.py",
        "ui/chad_connection.py",
        "ui/settings_sync.py",
        "ui/assets/netmon-roots-browser.png",
        "ui/assets/secure-browser.png",
        "ui/chad_model_selectors.py",
        "ui/tour_specs.py",
        "ui/terminal_helper.py",
        "ui/tabs/chad_settings_tab.py",
        "ui/tabs/chad_tab.py",
        "ui/tabs/download_scan_tab.py",
        "ui/tabs/log_tab.py",
        "ui/tabs/package_residue_tab.py",
        "ui/tabs/settings_connectivity.py",
        "ui/tabs/tools_tabs.py",
        "ui/widgets/text_analysis.py",
        "core/radio_multi_recording.py",
        "core/radio_sandbox.py",
        "features/radio_controller.py",
        "features/radio_multi_recording_controller.py",
        "netmon_radio_app.py",
    ):
        destination = package / relative
        shutil.copyfile(ROOT / "netmon" / relative, destination)
        destination.chmod(0o755 if relative == "app.py" else 0o644)
    for relative in ("core/standalone_setup.py", "ui/standalone_setup.py"):
        (package / relative).unlink()
    for language in ("de.json", "en.json"):
        path = package / "lang" / language
        texts = [
            line
            for line in path.read_text().splitlines(keepends=True)
            if not line.startswith(('    "standalone_setup_', '    "tour_'))
        ]
        translations = (
            (ROOT / "netmon" / "lang" / language).read_text().splitlines(keepends=True)
        )
        additions = [
            line
            for line in translations
            if line.startswith(
                (
                    '    "tour_',
                    '    "chad_connection_',
                    '    "chad_account_',
                    '    "chad_reasoning_',
                    '    "chad_status_online_unexpected_error"',
                    '    "chad_netmon_help_',
                    '    "chad_no_input"',
                    '    "chad_trace_empty"',
                    '    "chad_prepared_in_tab"',
                    '    "chad_handover_failed"',
                    '    "chad_path_check_first"',
                    '    "chad_process_check_first"',
                    '    "chad_roots_select_first"',
                    '    "hdd_open_',
                    '    "tooltip_hdd_slot_open"',
                    '    "baseline_quick_',
                    '    "baseline_fail2ban_',
                    '    "residue_',
                    '    "security_systemcheck_sudo_reason"',
                    '    "security_log_baseline_not_saved"',
                    '    "security_systemcheck_local_running"',
                    '    "security_systemcheck_preparing_analysis"',
                    '    "security_systemcheck_analysis_start_failed"',
                    '    "security_systemcheck_analysis_title"',
                    '    "security_systemcheck_step_',
                    '    "security_systemcheck_status_summary_',
                    '    "radio_settings_recordings_by_station"',
                    '    "settings_netmon_browser_menu"',
                    '    "settings_connectivity_',
                    '    "repository_guard_delete_',
                    '    "settings_roots_guard_autorun"',
                    '    "settings_roots_guard_autorun_root"',
                    '    "settings_roots_guard_autorun_root_tooltip"',
                    '    "roots_startup_sudo_reason"',
                    '    "tooltip_roots_light"',
                    '    "roots_status_check_incomplete"',
                    '    "roots_status_check_failed"',
                    '    "roots_status_not_checked"',
                    '    "roots_status_minor_changes"',
                    '    "backup_manager_handoff"',
                    '    "terminal_dock_clear"',
                )
            )
        ]
        updated = "".join([texts[0], *additions, *texts[1:]])
        json.loads(updated)
        path.write_text(updated)


def _write_control(stage, packages):
    control = stage / "DEBIAN/control"
    previous = control.read_text().splitlines()
    fields = dict(
        line.split(": ", 1)
        for line in previous
        if ": " in line and not line[0].isspace()
    )
    description = fields.pop("Description")
    dependencies = dict.fromkeys(
        dependency
        for value in (
            fields["Depends"],
            CHAD_ACCOUNT_DEPENDS,
            *(package["Depends"] for package in packages),
        )
        for dependency in value.split(", ")
    )
    # The combined package assumes ownership of the complete payload of each
    # old component. No separate removal transaction is needed during upgrade.
    replaces = []
    for package in packages:
        operator = (
            "<="
            if package["Package"] in {"netmon-linux-reader", "netmon-secure-browser"}
            else "="
        )
        replaces.append(f"{package['Package']} ({operator} {package['Version']})")
    provides = [
        f"{package['Package']} (= {package['Version']})" for package in packages
    ]
    recommends = dict.fromkeys(fields["Recommends"].split(", "))
    recommends.pop("netmon-web-browser-runtime", None)
    recommends["python3-apt"] = None
    fields.update(
        {
            "Version": VERSION,
            "Depends": ", ".join(dependencies),
            "Recommends": ", ".join(recommends),
            "Replaces": ", ".join(replaces),
            "Provides": ", ".join(provides),
        }
    )
    fields["Installed-Size"] = str(
        (
            sum(
                path.stat().st_size
                for path in stage.rglob("*")
                if path.is_file() and not path.is_symlink()
            )
            + 1023
        )
        // 1024
    )
    control.write_text(
        "".join(f"{key}: {value}\n" for key, value in fields.items())
        + f"Description: {description}\n"
        + "".join(line + "\n" for line in previous if line.startswith(" "))
    )
    checksums = []
    for path in sorted(stage.rglob("*")):
        if (
            path.is_file()
            and not path.is_symlink()
            and not path.is_relative_to(control.parent)
        ):
            with path.open("rb") as handle:
                digest = hashlib.file_digest(handle, "md5").hexdigest()
            checksums.append(f"{digest}  {path.relative_to(stage)}\n")
    (control.parent / "md5sums").write_text("".join(checksums))


def build(output):
    from build_netmon_secure_browser_deb import stage_profile_launcher_migration

    output = output.resolve()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    main, reader, firefox = map(_verified_input, (BASE, READER, FIREFOX))
    with TemporaryDirectory(prefix="netmon-suite-") as temporary:
        work = Path(temporary)
        stage = work / "stage"
        browser = work / "secure-browser.deb"
        subprocess.run(
            [
                str(ROOT / "secure-browser/.venv/bin/python"),
                "-B",
                str(ROOT / "scripts/build_netmon_secure_browser_deb.py"),
                "--output",
                str(browser),
            ],
            check=True,
        )
        subprocess.run(
            ["/usr/bin/dpkg-deb", "--raw-extract", str(main), str(stage)], check=True
        )
        _update_netmon_sources(stage)
        guide = stage / "usr/lib/netmon/docs/USER_GUIDE.md"
        guide.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "docs/USER_GUIDE.md", guide)
        guide.chmod(0o644)
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(ROOT / "scripts/build_docs_pdf.py"),
                "--html-only",
                "--docs",
                "USER_GUIDE.md",
                "--output-dir",
                str(stage / "usr/share/doc/netmon"),
            ],
            check=True,
        )
        packages = [
            _add_payload(package, work / name, stage, name)
            for package, name in (
                (reader, "netmon-linux-reader"),
                (browser, "netmon-secure-browser"),
                (firefox, "netmon-web-browser-runtime"),
            )
        ]
        marker = stage / (
            "usr/lib/netmon-secure-browser/runtime/lib/python3.12/site-packages/"
            "secure_browser/resources/netmon-managed-runtime"
        )
        marker.write_text("NetMonRoots\n", encoding="utf-8")
        marker.chmod(0o644)
        stage_secure_browser_apparmor(stage, "usr/lib/netmon-secure-browser")
        stage_profile_launcher_migration(stage, "usr/lib/netmon-secure-browser")
        _write_control(stage, packages)
        subprocess.run(
            [
                "/usr/bin/dpkg-deb",
                "--threads-max=2",
                "--root-owner-group",
                "--build",
                str(stage),
                str(output),
            ],
            check=True,
        )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / f"dist/netmon_{VERSION}_amd64.deb"
    )
    print(build(parser.parse_args().output))
