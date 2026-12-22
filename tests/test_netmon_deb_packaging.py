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
        'PKG_DIR="$1"\nAPP_PY_ROOT="$PKG_DIR/usr/lib/netmon/netmon"\nTOOLS_ROOT="$PKG_DIR/usr/lib/netmon/tools"\n'
        + fragment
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
        "dist/docs/netmon_dokumentation_1.1.22.html",
        "dist/docs/netmon_dokumentation_1.1.22.pdf",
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
    (published / f"netmon_dokumentation_{promotion.SUITE_APP_VERSION}.html").touch()
    manual = stage / "usr/share/man/man1"
    manual.mkdir(parents=True)

    promotion.stage_release_files(stage, "1.1.22")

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
