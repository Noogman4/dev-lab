import pytest

from netmon.modules.secure_browser.service import SecureBrowserService
from tools.secure_browser_manager import browser_container_builder as builder


def test_generated_desktop_target_round_trips_printable_path(tmp_path):
    profile = tmp_path / 'Profil\u00a0mit "Leerzeichen" \\ und 100% $ 👩\u200d💻'
    launcher, start = profile / "launcher.desktop", profile / "start.sh"
    profile.mkdir()
    command = builder.build_desktop_exec_command(launcher, start)
    launcher.write_text(f"[Desktop Entry]\nExec={command}\n", encoding="utf-8")

    assert "100%%" in command
    assert builder.parse_desktop_exec_target(launcher) == start
    assert SecureBrowserService._parse_exec_target({"Exec": command}) == start


def test_generated_desktop_entry_rejects_control_characters(tmp_path):
    start = tmp_path / "Eins\nZwei" / "start.sh"
    with pytest.raises(ValueError, match="unzulässige Zeichen"):
        builder.build_desktop_exec_command(tmp_path / "launcher.desktop", start)
    spec = builder.ContainerSpec(
        name="Beispiel",
        path=tmp_path / "Beispiel",
        allowed_domains=["example.test"],
        source_firefox_dir=tmp_path,
    )
    for build in (builder.build_launcher_content, builder.build_menu_launcher_content):
        with pytest.raises(ValueError, match="unzulässige Zeichen"):
            build(spec, "/tmp/Beispiel\x1b.png")
