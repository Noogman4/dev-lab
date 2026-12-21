"""The opt-in routes reviewed links and leaves the standard route available."""

import os
from pathlib import Path
import stat
import subprocess
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk

import pytest

from netmon.app import App
from netmon.core import standalone_menu
from netmon.features import links_controller, web_browser_controller as routing
from netmon.features import web_browser_downloads, web_browser_launcher
from netmon.main import (
    _cancel_pending_after_callbacks,
    _temporary_app_smoke_patches,
    main,
)
from netmon.modules.secure_browser import session
from netmon.ui.linux_help_reader import LinuxHelpReader
from netmon.ui.tabs.settings_tab import build_settings_general_system


@pytest.fixture
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    root.withdraw()
    try:
        yield root
    finally:
        root.destroy()


@pytest.fixture
def download_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "Config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "Browser state"))
    folder = tmp_path / "Browser state" / "netmon" / "web-browser" / "downloads"
    bookmarks = tmp_path / "Config" / "gtk-3.0" / "bookmarks"
    return folder, bookmarks


@pytest.mark.parametrize("legacy", [False, True])
def test_download_bookmark_preserves_other_locations(download_settings, legacy):
    folder, bookmarks = download_settings
    original = b"file:///somewhere Other\nsmb://server/share Share\n"
    original_path = Path.home() / ".gtk-bookmarks" if legacy else bookmarks
    original_path.parent.mkdir(parents=True, exist_ok=True)
    original_path.write_bytes(original)
    original_path.chmod(0o660)

    assert web_browser_downloads.bookmark_enabled() is False
    assert not folder.exists()
    web_browser_downloads.set_bookmark_enabled(True)
    web_browser_downloads.set_bookmark_enabled(True)
    assert bookmarks.read_text() == (
        original.decode() + folder.as_uri() + " NetMon-Downloads\n"
    )
    assert stat.S_IMODE(bookmarks.stat().st_mode) == (0o600 if legacy else 0o660)
    assert web_browser_downloads.bookmark_enabled() is True
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    download = folder / "example.zip"
    download.touch()

    web_browser_downloads.set_bookmark_enabled(False)
    assert web_browser_downloads.bookmark_enabled() is False
    assert bookmarks.read_bytes() == original
    assert original_path.read_bytes() == original
    assert download.is_file()


def test_existing_download_bookmark_is_not_duplicated(download_settings):
    folder, bookmarks = download_settings
    existing = f"{folder.as_uri()}/ My downloads\n".encode()
    bookmarks.parent.mkdir(parents=True)
    bookmarks.write_bytes(existing)

    assert web_browser_downloads.bookmark_enabled() is True
    web_browser_downloads.set_bookmark_enabled(True)
    assert bookmarks.read_bytes() == existing


@pytest.fixture
def browser_setup_app(tk_root):
    app = App.__new__(App)
    app.tr = lambda key, default=None: default or key
    for name in (
        "autostart_var",
        "radio_desktop_launcher_var",
        "var_start_security_monitoring",
        "var_button_sound",
        "var_netmon_browser",
    ):
        setattr(app, name, tk.BooleanVar(tk_root))
    for name in ("var_language", "var_theme_choice", "var_isp_dns_fallback_profile"):
        setattr(app, name, tk.StringVar(tk_root))
    app._language_choice_values = lambda: ("Deutsch",)
    return app


def test_setup_checkbox_is_default_off_and_saves_from_confirmed_row(
    tk_root, browser_setup_app, download_settings
):
    app = browser_setup_app
    app.settings = app._default_settings_payload()
    saved = []
    app.save_settings = lambda **_kwargs: saved.append(dict(app.settings))
    build_settings_general_system(app, tk_root, {"dark": "Dark"}, [])
    group = tk_root.winfo_children()[0]
    checks = {
        str(widget.cget("variable")): widget
        for widget in group.winfo_children()
        if isinstance(widget, ttk.Checkbutton)
    }
    browser = checks[str(app.var_netmon_browser)]
    assert browser.cget("text") == "Eigenen Browser aktivieren"
    assert not browser.instate(["selected"])
    assert app.settings[routing.SETTING] is False
    browser.invoke()
    browser.invoke()
    assert [payload[routing.SETTING] for payload in saved] == [True, False]


def test_setup_controls_bookmark_and_open_download_folder(
    tk_root, browser_setup_app, download_settings, monkeypatch
):
    folder, bookmarks = download_settings
    app = browser_setup_app
    monkeypatch.setattr(
        routing.messagebox,
        "showerror",
        lambda _title, text, **_kwargs: pytest.fail(text),
    )
    opened = []

    def open_path(path, **_kwargs):
        opened.append(path)
        return path.is_dir()

    app._open_path_with_xdg_open = open_path
    build_settings_general_system(app, tk_root, {"dark": "Dark"}, [])
    group = tk_root.winfo_children()[0]
    bookmark, button = [
        widget
        for widget in group.winfo_children()
        if int(widget.grid_info()["row"]) in (10, 11)
    ]
    assert isinstance(bookmark, ttk.Checkbutton)
    assert isinstance(button, ttk.Button)
    assert not bookmark.instate(["selected"])
    assert not bookmarks.exists()

    button.invoke()
    assert opened == [folder]
    assert folder.is_dir()
    bookmark.invoke()
    assert bookmark.instate(["selected"])
    assert web_browser_downloads.bookmark_enabled()
    bookmark.invoke()
    assert not bookmark.instate(["selected"])
    assert not web_browser_downloads.bookmark_enabled()


@pytest.mark.skipif(
    os.environ.get("NETMON_TEST_ISOLATED") != "1",
    reason="Requires private isolated desktop",
)
def test_download_button_above_system_rights(download_settings, monkeypatch):
    folder, _bookmarks = download_settings
    opened = []
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **_kw: subprocess.CompletedProcess(args, 1, stdout="", stderr=""),
    )
    monkeypatch.setattr(App, "security_build_baseline", lambda *_args: None)
    monkeypatch.setattr(
        App,
        "_open_path_with_xdg_open",
        lambda _self, path, **_kw: opened.append(path) or True,
    )

    with _temporary_app_smoke_patches(App):
        app = App(start_theme="pop")
        try:
            app.update_idletasks()
            downloads = app.btn_browser_downloads
            system_rights = app.btn_sudo_auth
            assert downloads.winfo_ismapped()
            assert downloads.winfo_x() == system_rights.winfo_x()
            assert downloads.winfo_width() == system_rights.winfo_width()
            assert (
                downloads.winfo_y() + downloads.winfo_height()
                <= system_rights.winfo_y()
            )
            downloads.invoke()
            assert opened == [folder]
            assert folder.is_dir()
        finally:
            _cancel_pending_after_callbacks(app)
            app.destroy()


def test_web_openers_never_use_the_default_browser_after_protected_error(
    tk_root, monkeypatch
):
    url = "https://www.7-zip.org/faq.html"
    calls = []

    def rejected(app, target):
        calls.append((app, target))
        return False

    monkeypatch.setattr(routing, "_queue_link", rejected)
    monkeypatch.setattr(
        links_controller.subprocess,
        "Popen",
        lambda *_a, **_kw: pytest.fail("Opened the standard browser"),
    )
    app = App.__new__(App)
    app.settings = {routing.SETTING: True}
    assert not app._open_url_with_xdg_open(url)
    assert not links_controller.open_external_target(app, url)
    tk_root.settings = app.settings
    reader = LinuxHelpReader(tk_root)
    assert not reader.open_source(url)
    assert calls == [(app, url), (app, url), (tk_root, url)]


def test_standalone_radio_reading_existing_setting(tmp_path, monkeypatch):
    monkeypatch.setattr(routing, "_queue_link", lambda _app, _url: True)
    radio = SimpleNamespace(netmon_config_dir=tmp_path)
    config = tmp_path / "config.json"
    assert routing.route_radio_if_enabled(radio, "https://example.org/") is None
    config.write_text('{"netmon_browser_enabled": "false"}', encoding="utf-8")
    assert routing.route_radio_if_enabled(radio, "https://example.org/") is None
    config.write_text('{"netmon_browser_enabled": true}', encoding="utf-8")
    assert routing.route_radio_if_enabled(radio, "https://example.org/") is True


def test_profile_has_one_owner_and_is_reusable(tmp_path):
    profile = tmp_path / "browser"
    with session._lock_profile(profile):
        with pytest.raises(session.BrowserSandboxError, match="bereits"):
            with session._lock_profile(profile):
                pytest.fail("Profile ownership was duplicated")
    with session._lock_profile(profile):
        assert (profile / "session.lock").is_file()


def test_dedicated_browser_reuses_strict_policy_with_general_web_access():
    policy = session._browser_policies(Path("/state"), Path("/firefox"))["policies"]
    assert policy["DisableTelemetry"] is True
    assert policy["PasswordManagerEnabled"] is False
    assert policy["DNSOverHTTPS"] == {"Enabled": False, "Locked": True}
    assert policy["HttpsOnlyMode"] == "enabled"
    assert policy["EnableTrackingProtection"] == {
        "Category": "strict",
        "Locked": True,
        "BaselineExceptions": True,
        "ConvenienceExceptions": True,
    }
    assert policy["NetworkPrediction"] is False
    assert policy["DefaultDownloadDirectory"] == "${home}/Downloads"
    assert policy["Bookmarks"] == [
        {
            "Title": "NetMonRoots",
            "URL": "https://netmonroots.com/",
            "Placement": "menu",
        }
    ]
    assert policy["Preferences"][
        "toolkit.legacyUserProfileCustomizations.stylesheets"
    ] == {
        "Value": True,
        "Status": "user",
    }
    assert "WebsiteFilter" not in policy


def test_native_wayland_lookup_requires_a_display_name(tmp_path, monkeypatch):
    monkeypatch.setenv("DISPLAY", ":1")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    with pytest.raises(session.BrowserSandboxError, match="Wayland-Sitzung"):
        session._wayland_socket()


def test_missing_provisioned_runtime_is_reported_without_starting(
    tmp_path, monkeypatch
):
    missing = Path("/netmon-test-missing-browser/firefox")
    lstat = Path.lstat

    def trusted_root(path):
        if path == Path("/"):
            return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0)
        return lstat(path)

    monkeypatch.setattr(Path, "lstat", trusted_root)
    monkeypatch.setattr(
        session,
        "_display_socket",
        lambda: pytest.fail("Started before checking the runtime"),
    )
    browser = session.BrowserSession(tmp_path / "profile", browser_dir=missing)
    browser.open("https://example.org/")
    try:
        assert browser._errors.get(timeout=5) == (
            f"Die eigene Firefox-Basis fehlt unter {missing}. "
            "Bitte das Paket netmon-web-browser-runtime installieren.",
            None,
        )
    finally:
        browser.close()
        browser._worker.join(timeout=5)


@pytest.mark.parametrize("confirmed", [False, True])
def test_x11_link_fallback_requires_confirmation(monkeypatch, confirmed):
    url = "https://example.org/link"
    browser = SimpleNamespace(take_error=lambda: ("Weston fehlt.", url))
    app = SimpleNamespace(
        _web_browser_session=browser,
        tr=lambda _key, default: default,
        after=lambda *_args: None,
    )
    opens = []

    def ask(_title, message, **kwargs):
        assert "Weston fehlt." in message
        assert "außerhalb der NetMon-Sandbox" in message
        assert kwargs["default"] == routing.messagebox.NO
        return confirmed

    monkeypatch.setattr(routing.messagebox, "askyesno", ask)
    monkeypatch.setattr(
        routing.subprocess, "Popen", lambda argv, **_kwargs: opens.append(argv)
    )
    routing._poll_errors(app, browser)
    assert opens == ([["/usr/bin/xdg-open", url]] if confirmed else [])


def test_browser_reports_x11_start_error_for_the_requested_link(tmp_path, monkeypatch):
    def fail(_directory, _url):
        raise session.X11DisplayError("Weston fehlt.")

    browser = session.BrowserSession(tmp_path)
    monkeypatch.setattr(browser, "_serve", lambda url: fail(None, url))
    url = "https://example.org/link"
    browser.open(url)
    try:
        assert browser._errors.get(timeout=5) == ("Weston fehlt.", url)
    finally:
        browser.close()
        browser._worker.join(timeout=5)


def test_nested_x11_keeps_brand_visible_in_weston_fullscreen_only():
    pref = "browser.netmon.nestedX11"
    state_dir = Path("/state")
    runtime = Path("/firefox")
    wayland = session._browser_policies(state_dir, runtime)
    x11 = session._browser_policies(state_dir, runtime, nested_x11=True)
    assert pref not in wayland["policies"]["Preferences"]
    assert x11["policies"]["Preferences"][pref] == {"Value": True, "Status": "locked"}


def test_installed_browser_menu_exec_is_the_packaged_entrypoint(monkeypatch):
    monkeypatch.setattr(
        standalone_menu,
        "__file__",
        "/usr/lib/netmon/netmon/core/standalone_menu.py",
    )
    assert standalone_menu.netmon_browser_command() == ("/usr/bin/netmon", "--browser")


def test_menu_command_opens_the_shared_protected_profile(tmp_path, monkeypatch):
    calls = []

    def serve(browser, url):
        assert browser._worker is None
        calls.append((browser.state_dir, url))

    monkeypatch.setattr(web_browser_launcher, "get_netmon_state_dir", lambda: tmp_path)
    monkeypatch.setattr(session.BrowserSession, "_serve", serve)
    assert main(["--browser"]) == 0
    assert calls == [(tmp_path / "web-browser", "https://netmonroots.com/")]


def test_menu_command_reports_the_protected_browser_error(tmp_path, monkeypatch):
    errors = []

    def serve(_browser, _url):
        raise session.BrowserSandboxError("Browser nicht verfügbar")

    monkeypatch.setattr(web_browser_launcher, "get_netmon_state_dir", lambda: tmp_path)
    monkeypatch.setattr(session.BrowserSession, "_serve", serve)
    monkeypatch.setattr(
        web_browser_launcher.messagebox, "showerror", lambda *args: errors.append(args)
    )
    assert main(["--browser"]) == 1
    assert errors == [("NetMonRoots Browser", "Browser nicht verfügbar")]
