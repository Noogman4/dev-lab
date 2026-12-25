import re
import os
import subprocess
import sys
import json
import shutil
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_main_deb_builder_uses_debian_compliant_install_locations():
    source = (PROJECT_ROOT / "scripts" / "build_netmon_deb.sh").read_text(
        encoding="utf-8"
    )

    assert 'APP_ROOT="$PKG_DIR/usr/lib/netmon"' in source
    assert 'ASSETS_ROOT="$PKG_DIR/usr/share/netmon/assets"' in source
    assert 'FUN_ASSETS_ROOT="$ASSETS_ROOT/fun"' in source
    assert 'DOCS_ROOT="$PKG_DIR/usr/share/doc/netmon"' in source
    assert '"$ROOT_DIR/packaging/netmon" "$PKG_DIR/usr/bin/netmon"' in source
    launcher = (PROJECT_ROOT / "packaging/netmon").read_text()
    assert 'NETMON_HOME="/usr/lib/netmon"' in launcher
    assert 'exec /usr/bin/python3 -I "$NETMON_HOME/netmon/main.py" "$@"' in launcher
    assert "PYTHONPATH" not in launcher
    assert "seed_netmon_log_pics_for_home" not in source
    assert 'APP_ROOT="$PKG_DIR/opt/netmon"' not in source


def test_main_deb_builder_bundles_code_the_classics_in_system_asset_path():
    source = (PROJECT_ROOT / "scripts" / "build_netmon_deb.sh").read_text(
        encoding="utf-8"
    )

    assert '"$ROOT_DIR/netmon/features/Code-the-Classics.zip"' in source
    assert '"$FUN_ASSETS_ROOT/Code-the-Classics.zip"' in source


def test_main_deb_builder_generates_required_policy_artifacts():
    source = (PROJECT_ROOT / "scripts" / "build_netmon_deb.sh").read_text(
        encoding="utf-8"
    )

    assert 'copy_file "$ROOT_DIR/packaging/copyright"' in source
    assert '"$DOCS_ROOT/changelog.gz"' in source
    assert '"$MAN_ROOT/netmon.1.gz"' in source
    assert '"$MAN_ROOT/netmon-uninstall.1.gz"' not in source
    assert "xargs -0 md5sum > DEBIAN/md5sums" in source
    assert 'find "$PKG_DIR" -type d -exec chmod 0755' in source
    assert 'find "$PKG_DIR" -type f -exec chmod 0644' in source


def test_offline_handbook_is_readable_under_a_restrictive_umask(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(PROJECT_ROOT / "scripts/build_docs_pdf.py"),
            "--version",
            "1.1.22",
            "--html-only",
            "--docs",
            "USER_GUIDE.md",
            "--output-dir",
            str(tmp_path),
        ],
        umask=0o077,
        check=True,
    )
    handbook = tmp_path / "netmon_dokumentation_1.1.22.html"
    assert handbook.stat().st_mode & 0o777 == 0o644
    page = handbook.read_text(encoding="utf-8")
    assert "Benutzeranleitung NetMon" in page
    ids = re.findall(r' id="([^"]+)"', page)
    assert len(set(ids)) == len(ids)
    targets = set(re.findall(r'href="#([^"]+)"', page))
    assert {"schlagwortregister", "festplatte-öffnen-und-aushängen"} <= targets
    assert not targets.difference(ids)
    assert "](#" not in page


def test_suite_control_keeps_description_and_installed_size_separate(tmp_path):
    from scripts import build_netmon_suite_deb

    control = tmp_path / "DEBIAN/control"
    control.parent.mkdir()
    control.write_text(
        "Package: netmon\n"
        "Depends: python3\n"
        "Recommends: netmon-web-browser-runtime\n"
        "Description: NetMon\n"
        " The extended description belongs to Description.\n"
    )

    build_netmon_suite_deb._write_control(tmp_path, [])

    fields = control.read_text().splitlines()
    size = next(line for line in fields if line.startswith("Installed-Size: "))
    assert size.split(": ", 1)[1].isdigit()
    assert fields[-2:] == [
        "Description: NetMon",
        " The extended description belongs to Description.",
    ]


def test_final_permission_normalization_keeps_all_launchers_executable(tmp_path):
    """Execute the real permission pass, then invoke a fixture directly."""
    source = (PROJECT_ROOT / "scripts/build_netmon_deb.sh").read_text()
    start = source.index('find "$PKG_DIR" -type d -exec chmod 0755')
    end = source.index("if (( WITH_PROJECTM_ADAPTERS ));", start)
    fragment = source[start:end]
    files = [
        "DEBIAN/postinst",
        "DEBIAN/prerm",
        "usr/bin/netmon",
        "usr/lib/netmon/browser/bwrap",
        "usr/lib/netmon/radio/bwrap",
        "usr/lib/netmon/netmon/app.py",
        "usr/lib/netmon/netmon/core/rkhunter_manager.py",
        "usr/lib/netmon/netmon/core/mozilla_esr_apt.py",
        "usr/lib/netmon/tools/secure_browser_manager/browser_container_builder.py",
    ]
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#!/bin/sh\nprintf "fixture-launcher-ready\\n"\n')
        path.chmod(0o644)
    desktop = tmp_path / "usr/share/applications/netmon-install.desktop"
    desktop.parent.mkdir(parents=True)
    desktop.write_text("[Desktop Entry]\nName=Fixture\n")
    command = (
        'PKG_DIR="$1"\nAPP_ROOT="$PKG_DIR/usr/lib/netmon"\n'
        'APP_PY_ROOT="$APP_ROOT/netmon"\nTOOLS_ROOT="$APP_ROOT/tools"\n' + fragment
    )
    result = subprocess.run(
        ["bash", "-c", command, "fixture", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    for name in files:
        assert (tmp_path / name).stat().st_mode & 0o777 == 0o755, name
    assert desktop.stat().st_mode & 0o777 == 0o644
    result = subprocess.run(
        [str(tmp_path / "usr/bin/netmon"), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "fixture-launcher-ready"


def test_netmon_apparmor_launcher_and_package_hooks_are_staged(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import netmon_browser_apparmor_packaging as packaging

    control = tmp_path / "DEBIAN"
    control.mkdir()
    for name in ("postinst", "prerm"):
        (control / name).write_text("#!/bin/sh\nset -e\nexit 0\n")
    packaging.stage_browser_apparmor(tmp_path)
    launcher = tmp_path / packaging.LAUNCHER_PATH
    profile = tmp_path / packaging.PROFILE_PATH
    assert launcher.stat().st_mode & 0o777 == 0o755
    assert profile.stat().st_mode & 0o777 == 0o644
    assert f"/{packaging.LAUNCHER_PATH}" in profile.read_text()
    assert "abort-remove" in (control / "postinst").read_text()
    assert "remove|deconfigure" in (control / "prerm").read_text()
    assert 'if [ "${1:-}" = remove ]; then' in (control / "prerm").read_text()
    assert (
        'runpy.run_path(str(helper))["_remove_cached_runtime"]()'
        in (control / "prerm").read_text()
    )
    for name in ("postinst", "prerm"):
        subprocess.run(["/bin/dash", "-n", str(control / name)], check=True)


def test_secure_browser_apparmor_profiles_can_coexist(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import netmon_browser_apparmor_packaging as packaging

    labels = set()
    for package in ("netmon-secure-browser", "netmon-secure-browser-standalone"):
        stage = tmp_path / package
        runtime = Path("usr/lib") / package
        launcher = runtime / packaging.SECURE_BROWSER_BWRAP
        control = stage / "DEBIAN"
        control.mkdir(parents=True)
        assert packaging.stage_secure_browser_apparmor(stage, runtime) == {}
        (stage / launcher).parent.mkdir(parents=True)
        (stage / launcher).touch(mode=0o755)
        (control / "postinst").write_text("#!/bin/sh\n# profile migration\nexit 0\n")

        payload = packaging.stage_secure_browser_apparmor(stage, runtime)
        directory = Path("usr/share") / package / "apparmor"
        profile = (directory / package).as_posix()
        lifecycle = (directory / "manage-profile").as_posix()
        assert set(payload) == {profile, lifecycle, launcher.as_posix()}
        text = payload[profile].read_text()
        assert f"profile {package}-launch /{launcher}" in text
        assert f"px -> {package}-launch//setup//&{package}-runtime" in text
        assert f"px -> {package}-launch//setup//&{package}-audio" in text
        assert text.count("audit deny capability,") == 2
        names = {
            line.split()[1] for line in text.splitlines() if line.startswith("profile ")
        }
        assert not labels.intersection(names)
        labels.update(names)
        assert "# profile migration" in (control / "postinst").read_text()
        for hook, action in (("postinst", "configure"), ("prerm", "remove")):
            path = control / hook
            assert f"/{lifecycle} {action} /{profile}" in path.read_text()
            subprocess.run(["/bin/dash", "-n", str(path)], check=True)


@pytest.mark.parametrize(
    "package", ["netmon-secure-browser", "netmon-secure-browser-standalone"]
)
def test_secure_browser_migration_failure_leaves_package_configured(
    tmp_path, monkeypatch, package
):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    from build_netmon_secure_browser_deb import stage_profile_launcher_migration
    from netmon_browser_apparmor_packaging import (
        SECURE_BROWSER_BWRAP,
        stage_secure_browser_apparmor,
    )

    tree = tmp_path / "package"
    control = tree / "DEBIAN"
    control.mkdir(parents=True)
    runtime = Path("usr/lib") / package
    wrapper = tree / runtime / SECURE_BROWSER_BWRAP
    wrapper.parent.mkdir(parents=True)
    wrapper.touch()
    migration = wrapper.parent.parent / "services/firefox/profile_launcher_migration.py"
    migration.parent.mkdir(parents=True)
    migration.touch()
    stage_secure_browser_apparmor(tree, runtime)
    stage_profile_launcher_migration(tree, runtime)

    passwd = tmp_path / "passwd"
    accounts = ("broken", "timeout", "regular")
    passwd.write_text(
        "".join(
            f"{user}:x:{uid}:{uid}::{tmp_path / user}:/bin/sh\n"
            for uid, user in enumerate(accounts, 1000)
        )
    )
    profile = tmp_path / "broken/.local/share/secure-browser/example"
    profile.mkdir(parents=True)
    shortcut = profile / "start.sh"
    shortcut.symlink_to("missing")

    runuser = tmp_path / "runuser"
    runuser.write_text(
        "#!/bin/sh\n"
        'printf "migration %s\\n" "$2"\n'
        'case "$2" in\n'
        '  broken) test ! -L "${6#HOME=}/.local/share/secure-browser/example/start.sh" ;;\n'
        "  timeout) exit 124 ;;\n"
        "esac\n"
    )
    runuser.chmod(0o755)
    postinst = control / "postinst"
    lifecycle = tree / "usr/share" / package / "apparmor/manage-profile"
    lifecycle.write_text('printf "AppArmor %s\\n" "$1"\n')
    script = (
        postinst.read_text()
        .replace("/etc/passwd", str(passwd))
        .replace("/usr/sbin/runuser", str(runuser))
        .replace(f"/{lifecycle.relative_to(tree)}", str(lifecycle))
    )
    assert "/usr/bin/timeout --kill-after=5s 30s" in script
    postinst.write_text(script)
    monkeypatch.delenv("DPKG_ROOT", raising=False)
    result = subprocess.run(
        ["/bin/dash", str(postinst), "configure"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.splitlines() == [
        "AppArmor configure",
        "migration broken",
        "migration timeout",
        "migration regular",
    ]
    assert "broken nicht vollständig umgestellt (Status 1)" in result.stderr
    assert "timeout nicht vollständig umgestellt (Status 124)" in result.stderr
    assert shortcut.is_symlink()


def test_main_deb_builder_never_restores_legacy_install_dns():
    import re

    source = (PROJECT_ROOT / "scripts/build_netmon_deb.sh").read_text()
    for phase in ("postinst", "prerm"):
        match = re.search(
            rf"^cat > \"\$PKG_DIR/DEBIAN/{phase}\" <<'([A-Z]+)'\n(.*?)^\1$",
            source,
            re.M | re.S,
        )
        assert match is not None
        assert not re.search(r"\b(nmcli|resolvectl|systemctl|nft|sudo)\b", match[2])
        assert not re.search(r"^\s*(?:/usr/sbin/)?ufw\s", match[2], re.M)
        if phase == "prerm":
            assert "ufw-snapshot/state.json" in match[2]
            assert '"-I", path, "removal"' in match[2]
    assert "restore_legacy_install_dns" not in source
    assert "restore_netmon_install_dns" not in source
    assert "install-dns-nm.state" not in source


def test_deb_test_version_rejects_non_test_versions_without_building():
    result = subprocess.run(
        [
            "bash",
            str(PROJECT_ROOT / "scripts/build_netmon_deb.sh"),
            "--test-version",
            "1.1.21",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "Test version must be" in result.stderr


def test_main_deb_policy_sources_exist():
    for relative_path in (
        "packaging/copyright",
        "packaging/changelog",
        "packaging/netmon.1",
        "packaging/netmon-uninstall.1",
        "packaging/netmon.doc-base",
        "packaging/netmon.lintian-overrides",
    ):
        assert (PROJECT_ROOT / relative_path).is_file()


def test_stable_suite_keeps_uninstall_manual_owned_by_manager(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    root = tmp_path / "source"
    monkeypatch.setattr(promotion, "ROOT", root)
    for relative in (
        "docs/USER_GUIDE.md",
        "dist/docs/netmon_dokumentation_1.1.27.html",
        "dist/docs/netmon_dokumentation_1.1.27.pdf",
        "packaging/changelog",
        "packaging/netmon.1",
        "packaging/netmon-uninstall.1",
    ):
        file_path = root / relative
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(relative, encoding="utf-8")

    stage = tmp_path / "suite"
    constants = stage / "usr/lib/netmon/netmon/config/constants.py"
    constants.parent.mkdir(parents=True)
    constants.write_text(f'NETMON_APP_VERSION = "{promotion.SUITE_APP_VERSION}"\n')
    (stage / "usr/lib/netmon/docs").mkdir()
    published = stage / "usr/share/doc/netmon"
    published.mkdir(parents=True)
    for ext in ("html", "pdf"):
        (
            published / f"netmon_dokumentation_{promotion.SUITE_APP_VERSION}.{ext}"
        ).touch()
    manual = stage / "usr/share/man/man1"
    manual.mkdir(parents=True)

    promotion.stage_release_files(stage, "1.1.27")

    assert sorted(path.name for path in published.glob("netmon_dokumentation_*")) == [
        "netmon_dokumentation_1.1.27.html",
        "netmon_dokumentation_1.1.27.pdf",
    ]
    assert sorted(path.name for path in manual.iterdir()) == ["netmon.1.gz"]


def test_shell_builder_installs_esr_policy_at_declared_path(tmp_path):
    source = (PROJECT_ROOT / "scripts/build_netmon_deb.sh").read_text()
    function = re.search(r"(?ms)^copy_file\(\) \{.*?^\}", source)[0]
    call = next(
        line
        for line in source.replace("\\\n", " ").splitlines()
        if line.startswith(
            'copy_file "$ROOT_DIR/packaging/com.netmonroots.NetMon.firefox-esr.policy"'
        )
    )
    subprocess.run(
        ["bash", "-eu", "-c", function + "\n" + call],
        env=dict(os.environ, ROOT_DIR=str(PROJECT_ROOT), PKG_DIR=str(tmp_path)),
        cwd=tmp_path,
        check=True,
    )
    name = "com.netmonroots.NetMon.firefox-esr.policy"
    policy = tmp_path / "usr/share/polkit-1/actions" / name
    assert policy.read_bytes() == (PROJECT_ROOT / "packaging" / name).read_bytes()
    assert policy.stat().st_mode & 0o777 == 0o644
    assert not (tmp_path / "+").exists()


def test_stable_suite_updates_browser_downloads_and_state_together(monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    assert {
        "core/state.py",
        "features/web_browser_downloads.py",
        "core/browser_domains.py",
        "modules/secure_browser/manager.py",
        "modules/secure_browser/service.py",
        "ui/tabs/download_scan_tab.py",
    }.issubset(promotion.RUNTIME_UPDATES)


def test_esr_policy_directories_are_traversable_with_restrictive_umask(
    tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    previous_umask = os.umask(0o007)
    try:
        promotion.stage_esr_policy(tmp_path)
    finally:
        os.umask(previous_umask)

    polkit = tmp_path / "usr/share/polkit-1"
    assert polkit.stat().st_mode & 0o777 == 0o755
    assert (polkit / "actions").stat().st_mode & 0o777 == 0o755


def test_suite_rejects_runtime_file_unreadable_by_normal_users(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    control = tmp_path / "DEBIAN/control"
    control.parent.mkdir()
    control.write_text(f"Version: {promotion.SUITE_VERSION}\nInstalled-Size: 1\n")
    module = tmp_path / "usr/lib/netmon/netmon/core/projectm_pack_files.py"
    module.parent.mkdir(parents=True)
    module.write_text("# Preset import\n")
    module.chmod(0o660)

    with pytest.raises(
        ValueError, match=r"Paketdateirechte: .*projectm_pack_files\.py"
    ):
        promotion.update_control(tmp_path, "1.1.22")
    assert not control.with_name("md5sums").exists()

    module.chmod(0o644)
    module.parent.chmod(0o700)
    promotion.update_control(tmp_path, "1.1.22")
    assert module.parent.stat().st_mode & 0o777 == 0o755
    assert (
        "usr/lib/netmon/netmon/core/projectm_pack_files.py"
        in control.with_name("md5sums").read_text()
    )


def test_deb_builders_do_not_duplicate_code_the_classics_archive():
    for script_name in ("build_netmon_deb.sh", "build_test_deb.sh"):
        source = (PROJECT_ROOT / "scripts" / script_name).read_text(encoding="utf-8")

        assert 'rm -f "$APP_PY_ROOT/features/Code-the-Classics.zip"' in source
        assert '"$FUN_ASSETS_ROOT/Code-the-Classics.zip"' in source


def test_site_bundle_publishes_current_r13_audit_and_keeps_archives():
    source = (PROJECT_ROOT / "scripts" / "build_netmon_site_bundle.sh").read_text(
        encoding="utf-8"
    )

    assert 'CURRENT_AUDIT_VERSIONED_HTML="security-audit-r13.html"' in source
    assert 'require_file "$ROOT_DIR/site/security-audit-r10.html"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf"' in source
    assert (
        'copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" '
        '"$PUBLIC_DIR/netmon_security_audit_2026.pdf"'
    ) in source
    assert (
        'copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf" '
        '"$PUBLIC_DIR/netmon_security_audit_2026_r11.pdf"'
    ) in source


def test_release_update_bundle_includes_r13_and_keeps_r12_r11_archives():
    source = (
        PROJECT_ROOT / "scripts" / "build_netmon_release_update_bundle.sh"
    ).read_text(encoding="utf-8")

    assert 'require_file "$ROOT_DIR/site/security-audit.html"' in source
    assert 'require_file "$ROOT_DIR/site/security-audit-r10.html"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf"' in source
    assert 'require_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf"' in source
    assert (
        'copy_release_file "$ROOT_DIR/site/security-audit.html" '
        '"$PUBLIC_DIR/security-audit-r13.html"'
    ) in source
    assert (
        'copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" '
        '"$PUBLIC_DIR/netmon_security_audit_2026.pdf"'
    ) in source
    assert (
        'copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf" '
        '"$PUBLIC_DIR/netmon_security_audit_2026_r11.pdf"'
    ) in source
    assert 'echo "  public_html/security-audit-r12.html"' in source
    assert 'echo "  public_html/security-audit-r13.html"' in source


def test_release_builders_derive_version_and_require_signatures():
    for script_name in (
        "build_netmon_deb.sh",
        "build_netmon_site_bundle.sh",
        "build_netmon_release_update_bundle.sh",
    ):
        source = (PROJECT_ROOT / "scripts" / script_name).read_text(encoding="utf-8")
        assert 'scripts/read_netmon_version.py")"' in source

    for script_name in (
        "build_netmon_site_bundle.sh",
        "build_netmon_release_update_bundle.sh",
    ):
        source = (PROJECT_ROOT / "scripts" / script_name).read_text(encoding="utf-8")
        assert "NETMON_ALLOW_UNSIGNED_BUILD" not in source
        assert "require_release_signing" in source
        assert "begin_release_build" in source
        assert "finish_release_build" in source
        assert 'python3 "$ROOT_DIR/scripts/check_release_consistency.py"' in source
        assert '"$MINISIGN_VERIFY_SCRIPT"' in source
        assert "maybe_sign_release" not in source


def test_current_package_metadata_is_consistent():
    result = subprocess.run(
        [sys.executable, "scripts/check_release_consistency.py", "--package-only"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_only_the_audited_amd64_base_is_admitted(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    assert promotion.SUITE_VERSION == "1.1.26"
    assert (
        promotion.SUITE_SHA256
        == "3cc275d553aee6f6ca57dccf91c6efc3bf848d12a01eae145efb11891b49f0f0"
    )
    pins = (PROJECT_ROOT / "packaging/release-assets.sha256").read_text()
    assert f"{promotion.SUITE_SHA256}  {promotion.SUITE_SOURCE}" in pins.splitlines()
    assert "suite17" not in pins
    monkeypatch.setattr(promotion, "ROOT", tmp_path)
    source = tmp_path / promotion.SUITE_SOURCE
    source.parent.mkdir(parents=True)
    source.write_bytes(b"other 1.1.26")
    manifest = tmp_path / "packaging/release-assets.sha256"
    manifest.parent.mkdir()
    manifest.write_text(f"{promotion.digest(source)}  {promotion.SUITE_SOURCE}\n")
    with pytest.raises(ValueError, match="geprüften NetMon"):
        promotion.checked_source(tmp_path)
    original = source.rename(tmp_path / "outside.deb")
    source.symlink_to(original)
    with pytest.raises(ValueError, match="Unsichere"):
        promotion.checked_source()


def test_checked_base_is_a_private_copy(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import promote_netmon_suite_deb as promotion

    monkeypatch.setattr(promotion, "ROOT", tmp_path)
    source = tmp_path / promotion.SUITE_SOURCE
    source.parent.mkdir(parents=True)
    source.write_bytes(b"fixture")
    monkeypatch.setattr(promotion, "SUITE_SHA256", promotion.digest(source))
    manifest = tmp_path / "packaging/release-assets.sha256"
    manifest.parent.mkdir()
    manifest.write_text(f"{promotion.SUITE_SHA256}  {promotion.SUITE_SOURCE}\n")

    def inspect(command, **kwargs):
        assert Path(command[2]) != source
        source.write_bytes(b"changed")
        return "Package: netmon\nVersion: 1.1.26\nArchitecture: amd64\n"

    monkeypatch.setattr(subprocess, "check_output", inspect)
    assert promotion.checked_source(tmp_path).read_bytes() == b"fixture"


def test_upgrade_from_previous_audit_builds(monkeypatch):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import build_netmon_secure_browser_deb as browser
    from build_netmon_standalone_download_debs import STANDALONE_SUFFIX
    from read_netmon_version import read_netmon_version

    reader = json.loads(
        (PROJECT_ROOT / "packaging/component-sources.json").read_text()
    )["netmon-linux-reader"]
    assert reader["commit"][:7] in reader["version"]
    for candidate, previous in (
        (read_netmon_version(), "1.1.26"),
        (browser.VERSION + STANDALONE_SUFFIX, "0.1.0~local5+standalone2"),
        (browser.VERSION + STANDALONE_SUFFIX, "0.1.0~local6+standalone3"),
        (
            reader["version"] + STANDALONE_SUFFIX,
            "0.1.0~dev0+git.20261222.6d99dd4+qt1+standalone3",
        ),
    ):
        subprocess.run(
            ["dpkg", "--compare-versions", candidate, "gt", previous], check=True
        )


@pytest.mark.parametrize(
    "filename, package",
    [
        ("secure-browser-amd64.deb", "netmon-secure-browser"),
        ("linux-command-reader-amd64.deb", "netmon-linux-reader"),
    ],
)
def test_component_versions_match_provenance(monkeypatch, filename, package):
    monkeypatch.syspath_prepend(str(PROJECT_ROOT / "scripts"))
    import build_netmon_secure_browser_deb as browser
    from build_netmon_standalone_download_debs import (
        COMPONENT_DIR,
        STANDALONE_SUFFIX,
        digest,
    )

    source = json.loads(
        (PROJECT_ROOT / "packaging/component-sources.json").read_text()
    )[package]
    assert re.fullmatch("[0-9a-f]{40}", source["commit"])
    if package == browser.PACKAGE:
        assert source["version"] == browser.VERSION
    pins = (PROJECT_ROOT / "packaging/release-assets.sha256").read_text().splitlines()
    assert f"{source['sha256']}  {COMPONENT_DIR}/{filename}" in pins
    packages = [line.split("  ") for line in pins if line.endswith("/" + filename)]
    assert len(packages) == 2
    if not any((PROJECT_ROOT / path).exists() for _, path in packages):
        pytest.skip("Component DEBs are separate release inputs")
    versions = {}
    for sha256, path in packages:
        deb = PROJECT_ROOT / path
        assert digest(deb) == sha256
        name, version = [
            subprocess.check_output(["dpkg-deb", "-f", deb, field], text=True).strip()
            for field in ("Package", "Version")
        ]
        versions[name] = version
    assert versions == {
        package: source["version"],
        package + "-standalone": source["version"] + STANDALONE_SUFFIX,
    }


def test_public_release_gate_remains_separate_from_local_test_package():
    version = subprocess.check_output(
        [sys.executable, "scripts/read_netmon_version.py"], cwd=PROJECT_ROOT, text=True
    ).strip()
    published = json.loads((PROJECT_ROOT / "site/latest-version.json").read_text())
    result = subprocess.run(
        [sys.executable, "scripts/check_release_consistency.py"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    beta = published.get("beta")
    beta_channel_matches = (
        "~beta" in version and isinstance(beta, dict) and beta.get("version") == version
    )
    if published["version"] == version or beta_channel_matches:
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert result.returncode == 1
        assert "site/latest-version.json" in result.stdout


def test_package_only_check_still_rejects_mismatched_package_version(tmp_path):
    files = (
        "scripts/check_release_consistency.py",
        "scripts/read_netmon_version.py",
        "netmon/config/constants.py",
        "docs/security/netmonroots.minisign.pub",
        "README.md",
        "docs/README.md",
        "docs/CONFIGURATION.md",
        "docs/DEB_PACKAGING_PLAN.md",
        "docs/CHANGELOG.md",
        "packaging/changelog",
        "packaging/netmon.1",
        "packaging/netmon-uninstall.1",
    )
    for name in files:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROJECT_ROOT / name, target)
    changelog = tmp_path / "packaging/changelog"
    changelog.write_text("netmon (0.0.0) unstable; urgency=low\n")
    result = subprocess.run(
        [sys.executable, "scripts/check_release_consistency.py", "--package-only"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "packaging/changelog: fehlt" in result.stdout


def test_release_public_key_is_pinned_in_repository_and_policy():
    key_file = PROJECT_ROOT / "docs" / "security" / "netmonroots.minisign.pub"
    key_lines = [
        line.strip()
        for line in key_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    policy = (PROJECT_ROOT / "SECURITY.md").read_text(encoding="utf-8")

    assert key_lines == [
        "untrusted comment: minisign public key 54BF5F1867BDD004",
        "RWQE0L1nGF+/VDIfeLCEp4x2UutfhhdCmPKSMTZY05kXJprqXyXfzo9R",
    ]
    assert key_lines[0].rsplit(" ", 1)[-1] in policy
    assert key_lines[1] in policy
    verifier = (PROJECT_ROOT / "scripts" / "verify_netmon_signature.sh").read_text(
        encoding="utf-8"
    )
    assert key_lines[1] in verifier


def test_production_lifecycle_always_verifies_before_promotion():
    source = (PROJECT_ROOT / "scripts/netmon_release_common.sh").read_text(
        encoding="utf-8"
    )
    assert "NETMON_ALLOW_UNSIGNED_BUILD" not in source
    assert "Release-Abbruch: minisign ist nicht installiert." in source
    assert 'cmp -s "$RELEASE_MINISIGN_PUBKEY" "$PINNED_MINISIGN_PUBKEY"' in source
    assert 'bash "$ROOT_DIR/scripts/verify_netmon_signature.sh"' in source
    assert '--promote-to "$OUTPUT_DIR"' in source
