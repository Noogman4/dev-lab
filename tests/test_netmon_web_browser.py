"""The opt-in routes reviewed links and leaves the standard route available."""

from io import BytesIO
import json
import os
from pathlib import Path
import stat
import subprocess
from threading import Event
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk

import pytest

from netmon.app import App
from netmon.core import mozilla_esr_apt, standalone_menu
from netmon.features import links_controller, web_browser_controller as routing
from netmon.features import web_browser_downloads, web_browser_launcher
from netmon.features import web_browser_updates
from netmon.main import (
    _cancel_pending_after_callbacks,
    _temporary_app_smoke_patches,
    main,
)
from netmon.modules.secure_browser import session
from netmon.ui.linux_help_reader import LinuxHelpReader
from netmon.ui.tabs.settings_browser import build_settings_browser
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
    app.add_tooltip = lambda *_args: None
    app.settings = app._default_settings_payload()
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
    saved = []
    app.save_settings = lambda **_kwargs: saved.append(dict(app.settings))
    general = ttk.Frame(tk_root)
    build_settings_general_system(app, general, {"dark": "Dark"}, [])
    assert not any(
        widget.cget("text") == "Eigenen Browser aktivieren"
        for widget in general.winfo_children()[0].winfo_children()
        if isinstance(widget, ttk.Checkbutton)
    )
    browser_tab = ttk.Frame(tk_root)
    build_settings_browser(app, browser_tab)
    group = browser_tab.winfo_children()[0]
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


def test_setup_checkbox_order_and_download_bookmark(
    tk_root, browser_setup_app, download_settings, monkeypatch
):
    _folder, bookmarks = download_settings
    app = browser_setup_app
    monkeypatch.setattr(
        routing.messagebox,
        "showerror",
        lambda _title, text, **_kwargs: pytest.fail(text),
    )
    build_settings_browser(app, tk_root)
    group = tk_root.winfo_children()[0]
    checks = [w for w in group.winfo_children() if isinstance(w, ttk.Checkbutton)]
    assert [w.cget("text") for w in checks] == [
        "Eigenen Browser aktivieren",
        "Eigenen Browser im Menü anzeigen",
        "Passwörter im Browser speichern erlauben",
        "Browser-Downloads als Lesezeichen im Dateimanager anzeigen",
        "Benachrichtigungsanfragen blockieren",
        "Verlauf beim Beenden löschen",
    ]
    assert [int(w.grid_info()["row"]) for w in checks] == list(range(6))
    assert {int(w.grid_info()["column"]) for w in checks} == {0}
    bookmark = checks[3]
    assert not bookmark.instate(["selected"])
    assert not bookmarks.exists()

    bookmark.invoke()
    assert bookmark.instate(["selected"])
    assert web_browser_downloads.bookmark_enabled()
    bookmark.invoke()
    assert not bookmark.instate(["selected"])
    assert not web_browser_downloads.bookmark_enabled()


@pytest.mark.parametrize(
    ("setting", "variable", "default"),
    [
        (session.PASSWORD_SETTING, "var_netmon_browser_passwords", False),
        (
            session.BLOCK_NOTIFICATIONS_SETTING,
            "var_netmon_browser_block_notifications",
            True,
        ),
        (session.CLEAR_HISTORY_SETTING, "var_netmon_browser_clear_history", False),
    ],
)
def test_setup_policy_checkbox_saves_and_reverts_failed_writes(
    tk_root,
    browser_setup_app,
    download_settings,
    monkeypatch,
    setting,
    variable,
    default,
):
    app = browser_setup_app
    monkeypatch.setattr(routing.messagebox, "showerror", lambda *_args, **_kw: None)
    saved = []

    def save(**_kwargs):
        saved.append(app.settings[setting])
        return len(saved) != 2

    app.save_settings = save
    build_settings_browser(app, tk_root)
    check = next(
        widget
        for widget in tk_root.winfo_children()[0].winfo_children()
        if isinstance(widget, ttk.Checkbutton)
        and str(widget.cget("variable")) == str(getattr(app, variable))
    )
    assert check.instate(["selected"]) is default
    check.invoke()
    assert app.settings[setting] is (not default)
    check.invoke()
    assert check.instate(["selected"]) is (not default)
    assert app.settings[setting] is (not default)
    check.invoke()
    assert check.instate(["selected"]) is default
    assert saved == [not default, default, default]


@pytest.mark.parametrize("value", [True, False, "true", None])
def test_browser_policies_read_saved_booleans_without_touching_logins(
    tmp_path, monkeypatch, value
):
    config = tmp_path / "Config" / "config.json"
    config.parent.mkdir()
    if value is not None:
        config.write_text(
            json.dumps(
                {
                    session.PASSWORD_SETTING: value,
                    session.BLOCK_NOTIFICATIONS_SETTING: value,
                    session.CLEAR_HISTORY_SETTING: value,
                }
            )
        )
    monkeypatch.setattr(session, "netmon_documents_path", lambda: str(tmp_path))
    state = tmp_path / "state"
    login_file = state / "profile" / "logins.json"
    login_file.parent.mkdir(parents=True)
    login_file.write_text("test-sentinel")
    policy = session._browser_policies(
        state, Path("/firefox"), settings=session._load_browser_settings()
    )["policies"]
    assert policy["PasswordManagerEnabled"] is (value is True)
    assert policy["OfferToSaveLogins"] is (value is True)
    assert ("Notifications" in policy["Permissions"]) is (value is not False)
    if value is True:
        clearing = policy["SanitizeOnShutdown"]
        assert {key for key, enabled in clearing.items() if enabled} == {
            "History",
            "Locked",
        }
        assert clearing["Cookies"] is False
        assert clearing["Sessions"] is False
    else:
        assert "SanitizeOnShutdown" not in policy
    assert login_file.read_text() == "test-sentinel"


def test_invalid_selection_warns_in_setup_even_offline(
    tk_root, browser_setup_app, monkeypatch, tmp_path
):
    def invalid_selection():
        raise mozilla_esr_apt.RuntimeStateError("invalid")

    monkeypatch.setattr(session, "FIREFOX_DIR", tmp_path)
    monkeypatch.setattr(session, "FIREFOX_UPDATE_DIR", tmp_path / "missing")
    monkeypatch.setattr(session, "_managed_runtime", lambda path: path)
    monkeypatch.setattr(session, "_runtime_version", lambda path: (153, 7, 0))
    monkeypatch.setattr(mozilla_esr_apt, "active_runtime", invalid_selection)
    build_settings_browser(browser_setup_app, tk_root)
    group = tk_root.winfo_children()[0]
    version, _ = [w for w in group.winfo_children() if isinstance(w, ttk.Label)]
    assert "Ersatzversion" in version.cget("text")
    assert "153.7.0" in version.cget("text")


def test_browser_update_button_reports_installed_mozilla_package(
    tk_root, browser_setup_app, download_settings, monkeypatch
):
    monkeypatch.setattr(
        web_browser_updates, "installed_status", lambda: ((153, 7, 0), False)
    )
    monkeypatch.setattr(
        web_browser_updates,
        "update_browser",
        lambda *_args: web_browser_updates.UpdateStatus((153, 9, 0), (153, 9, 0), True),
    )
    build_settings_browser(browser_setup_app, tk_root)
    group = tk_root.winfo_children()[0]
    (button,) = [w for w in group.winfo_children() if isinstance(w, ttk.Button)]
    version, status = [w for w in group.winfo_children() if isinstance(w, ttk.Label)]
    assert button.cget("text") == "Firefox ESR aktualisieren"
    assert int(version.grid_info()["row"]) == int(button.grid_info()["row"]) == 6
    assert not status.winfo_manager()
    button.invoke()
    assert int(status.grid_info()["row"]) == 7
    assert button.instate(["disabled"])
    tk_root.after(300, tk_root.quit)
    tk_root.mainloop()
    text = status.getvar(status.cget("textvariable"))
    assert "153.9.0" in text
    assert "beim nächsten Browserstart verwendet" in text
    assert version.getvar(version.cget("textvariable")) == "Firefox ESR 153.9.0"
    assert not button.instate(["disabled"])


def test_legacy_esr_build_still_reads_mozilla_release_metadata(monkeypatch):
    class Response(BytesIO):
        status = 200

    class Connection:
        def __init__(self, host, *, timeout):
            assert host == "product-details.mozilla.org" and timeout == 5

        def request(self, method, path, *, headers):
            assert (method, path) == ("GET", "/1.0/firefox_versions.json")
            assert headers == {"Accept": "application/json"}

        def getresponse(self):
            return Response(
                b'{"FIREFOX_ESR":"153.9.0esr","LATEST_FIREFOX_VERSION":"162.0"}'
            )

        def close(self):
            pass

    monkeypatch.setattr(web_browser_updates.http.client, "HTTPSConnection", Connection)
    assert web_browser_updates.latest_esr_release() == "153.9.0esr"


def test_esr_update_publishes_new_runtime_without_waiting_for_the_profile(
    monkeypatch, tmp_path
):
    package = mozilla_esr_apt.Candidate("153.9.0esr~build1", "amd64", 1024, "a" * 64)
    monkeypatch.setattr(mozilla_esr_apt, "available_package", lambda: package)
    monkeypatch.setattr(mozilla_esr_apt, "installed_package", lambda: None)
    monkeypatch.setattr(
        web_browser_updates, "installed_version", lambda: package.release
    )
    events = []
    runtime = mozilla_esr_apt.ActiveRuntime(package.version, tmp_path / "mozilla", "")

    def install(found, *, repair):
        assert found is package
        assert not repair
        events.append("installed")

    monkeypatch.setattr(
        session,
        "_lock_profile",
        lambda _: pytest.fail("Update locked a running profile"),
    )
    monkeypatch.setattr(web_browser_updates, "_install_package", install)
    monkeypatch.setattr(
        mozilla_esr_apt,
        "active_runtime",
        lambda: runtime if "installed" in events else None,
    )
    monkeypatch.setattr(
        session, "_internal_browser_runtime", lambda _path: runtime.directory
    )
    monkeypatch.setattr(session, "_runtime_version", lambda _path: package.release)
    result = web_browser_updates.update_browser(events.append, Event())
    assert events == ["installing", "installed"]
    assert result == web_browser_updates.UpdateStatus(
        package.release, package.release, True
    )


def test_esr_update_repairs_current_package_if_runtime_is_unusable(
    monkeypatch, tmp_path
):
    package = mozilla_esr_apt.Candidate("153.9.0esr~build1", "amd64", 1024, "a" * 64)
    monkeypatch.setattr(mozilla_esr_apt, "available_package", lambda: package)
    monkeypatch.setattr(mozilla_esr_apt, "installed_package", lambda: package.version)
    installed = []
    active = mozilla_esr_apt.ActiveRuntime(package.version, tmp_path / "mozilla", "")

    def runtime(_path):
        if not installed:
            raise session.BrowserSandboxError("Unvollständige Runtime")
        return active.directory

    def repair(found, *, repair):
        assert found is package and repair
        installed.append(package)

    monkeypatch.setattr(session, "_internal_browser_runtime", runtime)
    monkeypatch.setattr(session, "_runtime_version", lambda _path: package.release)
    monkeypatch.setattr(
        mozilla_esr_apt, "active_runtime", lambda: active if installed else None
    )
    monkeypatch.setattr(web_browser_updates, "_install_package", repair)
    result = web_browser_updates.update_browser(lambda _step: None, Event())
    assert result.updated and result.installed == package.release


def test_internal_browser_runtime_prefers_verified_mozilla_at_equal_esr(
    monkeypatch, tmp_path
):
    bundled, legacy, mozilla = (
        tmp_path / name for name in ("bundled", "legacy", "mozilla")
    )
    for path in (bundled, legacy, mozilla):
        path.mkdir()
    monkeypatch.setattr(session, "FIREFOX_DIR", bundled)
    monkeypatch.setattr(session, "FIREFOX_UPDATE_DIR", legacy)
    monkeypatch.setattr(session, "_managed_runtime", lambda path: path)
    monkeypatch.setattr(
        session, "_runtime_version", lambda path: (153, 9 if path != bundled else 8, 0)
    )
    monkeypatch.setattr(mozilla_esr_apt, "active_runtime", lambda: None)
    assert session._internal_browser_runtime(bundled) == legacy
    monkeypatch.setattr(
        mozilla_esr_apt,
        "active_runtime",
        lambda: mozilla_esr_apt.ActiveRuntime("153.9.0esr~build1", mozilla, ""),
    )
    assert session._internal_browser_runtime(bundled) == mozilla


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
    assert policy["HttpsOnlyMode"] == "force_enabled"
    assert policy["DisableSecurityBypass"] == {
        "InvalidCertificate": True,
        "SafeBrowsing": True,
    }
    for pref in ("extensions.update.enabled", "extensions.update.autoUpdateDefault"):
        assert policy["Preferences"][pref] == {"Value": True, "Status": "locked"}
    settings = policy["ExtensionSettings"]
    assert settings == {
        "*": {"installation_mode": "blocked"},
        "uBlock0@raymondhill.net": {
            "installation_mode": "force_installed",
            "install_url": "https://addons.mozilla.org/firefox/downloads/latest/ublock-origin/latest.xpi",
            "updates_disabled": False,
        },
        "{73a6fe31-595d-460b-a920-fcc0f8843232}": {
            "installation_mode": "allowed",
            "updates_disabled": False,
        },
    }
    assert policy["Permissions"] == {
        name: {"BlockNewRequests": True, "Locked": True}
        for name in ("Camera", "Microphone", "Location", "Notifications")
    }
    assert "Autoplay" not in policy["Permissions"]
    assert "SanitizeOnShutdown" not in policy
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
        },
        {
            "Title": "NoScript (optional)",
            "URL": "https://addons.mozilla.org/firefox/addon/noscript/",
            "Placement": "menu",
        },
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


def test_invalid_runtime_selection_is_reported_without_losing_worker(
    tmp_path, monkeypatch
):
    url = "https://example.org/"
    browser = session.BrowserSession(tmp_path / "profile")
    started = Event()
    start_attempts = []

    def serve_profile(*_args):
        start_attempts.append(True)
        if len(start_attempts) == 1:
            raise session.BrowserSandboxError("Ungültige Laufzeitauswahl")
        started.set()

    monkeypatch.setattr(browser, "_serve_profile", serve_profile)
    browser.open(url)
    try:
        assert browser._errors.get(timeout=5) == ("Ungültige Laufzeitauswahl", None)
        browser.open(url)
        assert started.wait(5)
        assert browser._worker.is_alive()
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
