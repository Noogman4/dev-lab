import pytest

from netmon.core import standalone_menu as menu


@pytest.fixture
def menu_dirs(tmp_path, monkeypatch):
    data = tmp_path / "user"
    system = tmp_path / "system"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_DATA_DIRS", str(system))
    (data / "applications").mkdir(parents=True)
    (system / "applications").mkdir(parents=True)
    return data / "applications", system / "applications"


def test_reader_can_hide_and_restore_existing_system_launcher(menu_dirs):
    user, system = menu_dirs
    original = (
        "[Desktop Entry]\nType=Application\nName=Linux Reader\n"
        "Exec=/usr/bin/true\nIcon=netmon-linux-reader\n"
    )
    system_entry = system / menu.LINUX_READER.desktop_id
    system_entry.write_text(original)
    override = user / system_entry.name

    assert menu.menu_visible(menu.LINUX_READER)
    menu.set_menu_visible(menu.LINUX_READER, False, ())
    assert not menu.menu_visible(menu.LINUX_READER)
    assert "NoDisplay=true\n" in override.read_text()
    assert "Icon=netmon-linux-reader\n" in override.read_text()
    assert system_entry.read_text() == original

    menu.set_menu_visible(menu.LINUX_READER, True, ("/usr/bin/true",))
    assert menu.menu_visible(menu.LINUX_READER)
    assert not override.exists()


def test_browser_menu_entry_keeps_icon_and_profile_shortcuts(menu_dirs):
    user, _ = menu_dirs
    profile = user / "secure-browser-example.desktop"
    profile.write_text("[Desktop Entry]\nName=Example profile\n")
    icon = "/test icons/Secure Browser.png"
    launcher = ("/usr/bin/true", "-qwindowicon", icon)

    assert not menu.menu_visible(menu.SECURE_BROWSER)
    menu.set_menu_visible(menu.SECURE_BROWSER, True, launcher)
    content = (user / menu.SECURE_BROWSER.desktop_id).read_text()
    assert menu.menu_visible(menu.SECURE_BROWSER)
    assert f'Exec=/usr/bin/true -qwindowicon "{icon}"\n' in content
    assert f"Icon={menu.SECURE_BROWSER.icon}\n" in content
    menu.set_menu_visible(menu.SECURE_BROWSER, False, ())
    assert not menu.menu_visible(menu.SECURE_BROWSER)
    assert profile.read_text() == "[Desktop Entry]\nName=Example profile\n"


def test_a_custom_reader_entry_retains_other_groups_and_fields(menu_dirs):
    user, _ = menu_dirs
    local = user / menu.LINUX_READER.desktop_id
    original = (
        "# User customization\n[Desktop Entry]\nType=Application\nName=Custom Reader\n"
        "Exec=/usr/bin/true\nIcon=my-reader\n[Desktop Action Open]\nExec=/usr/bin/true\n"
    )
    local.write_text(original)
    menu.set_menu_visible(menu.LINUX_READER, False, ())
    assert not menu.menu_visible(menu.LINUX_READER)
    menu.set_menu_visible(menu.LINUX_READER, True, ("/usr/bin/true",))
    assert local.read_text() == original


@pytest.mark.parametrize("visible", [True, False])
def test_managed_entry_adopts_installed_launcher_and_preserves_visibility(
    menu_dirs, visible
):
    user, system = menu_dirs
    entry = menu.SECURE_BROWSER
    old = user / entry.desktop_id
    old.write_text(
        "# NetMonRoots standalone menu entry\n[Desktop Entry]\nType=Application\n"
        "Name=Secure Browser\nExec=/old/development/secure-browser\n"
        "TryExec=/old/development/secure-browser\n"
        + ("" if visible else "NoDisplay=true\n")
    )
    (system / entry.desktop_id).write_text(
        "[Desktop Entry]\nType=Application\nName=Secure Browser\n"
        "Exec=/usr/bin/true\nTryExec=/usr/bin/true\nIcon=secure-browser\n"
        "NoDisplay=true\n"
    )

    menu.refresh_managed_menu_entry(entry)

    assert "Exec=/usr/bin/true\n" in old.read_text()
    assert menu.menu_visible(entry) is visible


def test_symlink_desktop_file_is_left_untouched(menu_dirs, tmp_path):
    user, _ = menu_dirs
    target = tmp_path / "elsewhere.desktop"
    target.write_text("[Desktop Entry]\nName=User's file\n")
    local = user / menu.LINUX_READER.desktop_id
    local.symlink_to(target)

    with pytest.raises(OSError):
        menu.set_menu_visible(menu.LINUX_READER, False, ())

    assert local.is_symlink()
    assert target.read_text() == "[Desktop Entry]\nName=User's file\n"


def test_failed_menu_write_leaves_no_partial_desktop_file(menu_dirs, monkeypatch):
    user, _ = menu_dirs

    def fail(*_args):
        raise PermissionError("simulated write failure")

    monkeypatch.setattr(menu.os, "replace", fail)
    with pytest.raises(PermissionError):
        menu.set_menu_visible(menu.SECURE_BROWSER, True, ("/usr/bin/true",))
    assert not list(user.iterdir())
