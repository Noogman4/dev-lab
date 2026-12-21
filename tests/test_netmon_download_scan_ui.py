import inspect
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

import pytest

from netmon.app import App
from netmon.ui.tabs.download_scan_tab import (
    build_download_scan_actions,
    build_download_scan_content,
    build_download_scan_prequarantine_actions,
)
from netmon.ui.tabs.security_tabs import build_security_tabs


class DummyVar:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def test_download_scan_tab_source_contains_startup_checkbox():
    source = inspect.getsource(App.build_download_scan_tab)
    content_source = inspect.getsource(build_download_scan_content)
    actions_source = inspect.getsource(build_download_scan_prequarantine_actions)

    assert "build_download_scan_content(self)" in source
    assert (
        "build_download_scan_prequarantine_actions(app, temp_group)" in content_source
    )
    assert 'text="Temp-Ordner aktivieren"' in actions_source
    assert 'text="Temp-Ordner deaktivieren"' in actions_source
    assert 'text="Temp-Ordner öffnen"' in actions_source
    assert 'text="Pfad kopieren"' in actions_source
    assert 'text="Temp-Ordner leeren"' in actions_source
    assert "command=app.disable_download_scan_temp_folder" in actions_source
    assert (
        'text="Vor-Quarantäne bei NetMon-Start automatisch aktivieren"'
        in actions_source
    )
    assert "variable=app.download_scan_prequarantine_startup_var" in actions_source
    assert "command=app.on_download_scan_prequarantine_startup_toggle" in actions_source
    assert "temp_manage_btns = ttk.Frame(temp_btns)" in actions_source
    assert "temp_access_btns = ttk.Frame(temp_btns)" in actions_source


def test_browser_scan_button_imports_the_selected_download(tmp_path, monkeypatch):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    root.withdraw()
    try:
        state = tmp_path / "state"
        monkeypatch.setenv("XDG_STATE_HOME", str(state))
        browser_folder = state / "netmon" / "web-browser" / "downloads"
        for directory in (
            state,
            state / "netmon",
            browser_folder.parent,
            browser_folder,
        ):
            directory.mkdir(mode=0o700)
        original = browser_folder / "example.zip"
        original.write_bytes(b"synthetic download")
        temporary = tmp_path / "pre-quarantine"
        temporary.mkdir(mode=0o700)

        app = App.__new__(App)
        app.tr = lambda _key, fallback: fallback
        app._normalized_download_scan_temp_dir = lambda: str(temporary)
        app.prepare_download_scan_workspace = lambda **_kwargs: None
        app._set_download_scan_status = lambda **_kwargs: None
        app._update_download_scan_result_text = lambda _text: None
        scans = []
        app.scan_selected_download_scan_file = lambda: scans.append(
            Path(app.download_scan_selected_file)
        )
        monkeypatch.setattr(
            messagebox, "showerror", lambda _title, text, **_kwargs: pytest.fail(text)
        )
        selections = iter((str(original), "", ""))
        initial_dirs = []

        def select_file(**kwargs):
            initial_dirs.append(Path(kwargs["initialdir"]))
            return next(selections)

        monkeypatch.setattr(filedialog, "askopenfilename", select_file)
        build_download_scan_actions(app, root)
        actions = root.winfo_children()[0]
        browser_button = next(
            widget
            for widget in actions.winfo_children()
            if widget.winfo_class() == "TButton"
        )
        assert browser_button.cget("text") == "Browser-Download prüfen …"
        browser_button.invoke()
        browser_button.invoke()
        app.btn_download_scan_scan_file.invoke()

        imported = temporary / original.name
        assert initial_dirs == [browser_folder, browser_folder, temporary]
        assert scans == [imported]
        assert imported.read_bytes() == original.read_bytes() == b"synthetic download"
    finally:
        root.destroy()


def test_prepare_download_scan_startup_state_only_prepares_when_enabled():
    app = App.__new__(App)
    app.download_scan_temp_dir_var = DummyVar("")
    app.download_scan_prequarantine_startup_var = DummyVar(False)

    calls = []
    app._normalized_download_scan_temp_dir = lambda: "/tmp/netmon-download-scan"
    app._refresh_download_scan_temp_security_status = lambda: calls.append("refresh")
    app.create_download_scan_temp_folder = lambda: calls.append("activate")
    app.after = lambda delay, callback: calls.append(("after", delay, callback))

    app.prepare_download_scan_startup_state()

    assert app.download_scan_temp_dir_var.get() == "/tmp/netmon-download-scan"
    assert calls == ["refresh"]

    app.download_scan_prequarantine_startup_var.set(True)
    calls.clear()

    app.prepare_download_scan_startup_state()

    assert app.download_scan_temp_dir_var.get() == "/tmp/netmon-download-scan"
    assert calls == ["refresh", ("after", 800, app.create_download_scan_temp_folder)]


def test_download_scan_prequarantine_startup_toggle_persists_setting():
    app = App.__new__(App)
    app.settings = {}
    app.download_scan_prequarantine_startup_var = DummyVar(True)

    calls = []
    app.save_settings = lambda log_success=False: calls.append(log_success)

    app.on_download_scan_prequarantine_startup_toggle()

    assert app.settings["download_scan_prequarantine_startup"] is True
    assert calls == [False]


def test_download_scan_prequarantine_startup_toggle_disables_active_mount():
    app = App.__new__(App)
    app.settings = {}
    app.download_scan_prequarantine_startup_var = DummyVar(False)

    calls = []
    app.save_settings = lambda log_success=False: calls.append(("save", log_success))
    app.disable_download_scan_temp_folder = lambda **kwargs: calls.append(
        ("disable_action", kwargs)
    )

    app.on_download_scan_prequarantine_startup_toggle()

    assert app.settings["download_scan_prequarantine_startup"] is False
    assert calls[0] == ("save", False)
    assert calls[1] == (
        "disable_action",
        {"log_message": "Vor-Quarantäne-Autostart deaktiviert"},
    )


def test_disable_download_scan_temp_folder_updates_status_and_result():
    app = App.__new__(App)

    calls = []
    app._disable_download_scan_secure_mount = (
        lambda interactive=False: calls.append(("disable", interactive)) or True
    )
    app._set_download_scan_status = lambda **kwargs: calls.append(("status", kwargs))
    app._update_download_scan_result_text = lambda message: calls.append(
        ("result", message)
    )
    app._normalized_download_scan_temp_dir = lambda: "/tmp/netmon-download-scan"

    result = app.disable_download_scan_temp_folder(log_message="manual disable")

    assert result is True
    assert calls[0] == ("disable", True)
    assert calls[1] == (
        "status",
        {
            "status": "🟡 ungeprüft",
            "result": "Vor-Quarantäne deaktiviert",
            "last_scan": "Noch kein Scan",
            "log_message": "manual disable",
        },
    )
    assert calls[2][0] == "result"


def test_copy_download_scan_temp_folder_path_updates_clipboard_and_status():
    app = App.__new__(App)
    app._normalized_download_scan_temp_dir = lambda: "/tmp/netmon-download-scan"

    clipboard = {}
    calls = []
    app.clipboard_clear = lambda: clipboard.__setitem__("text", "")
    app.clipboard_append = lambda text: clipboard.__setitem__("text", text)
    app._set_download_scan_status = lambda **kwargs: calls.append(("status", kwargs))
    app.log_safe = lambda message: calls.append(("log", message))

    result = app.copy_download_scan_temp_folder_path()

    assert result is True
    assert clipboard["text"] == "/tmp/netmon-download-scan"
    assert calls == [
        (
            "status",
            {
                "result": "Temp-Ordner-Pfad kopiert",
                "log_message": "Temp-Ordner-Pfad kopiert: /tmp/netmon-download-scan",
            },
        )
    ]


def test_copy_download_scan_temp_folder_path_logs_copy_failure():
    app = App.__new__(App)
    app._normalized_download_scan_temp_dir = lambda: "/tmp/netmon-download-scan"

    calls = []
    app.clipboard_clear = lambda: None
    app.clipboard_append = lambda _text: (_ for _ in ()).throw(RuntimeError("kaputt"))
    app._set_download_scan_status = lambda **kwargs: calls.append(("status", kwargs))
    app.log_safe = lambda message: calls.append(("log", message))

    result = app.copy_download_scan_temp_folder_path()

    assert result is False
    assert calls == [("log", "Temp-Ordner-Pfad konnte nicht kopiert werden: kaputt")]


def test_run_download_scan_source_uses_clamav_database_args_and_nonfatal_helper():
    source = inspect.getsource(App._run_download_scan)

    assert "self._clamav_database_args()" in source
    assert "self._clamav_allows_nonfatal_scan_completion(out, scanned_files)" in source


def test_clamav_helper_wrappers_are_exposed_on_app():
    database_source = inspect.getsource(App._clamav_database_args)
    nonfatal_source = inspect.getsource(App._clamav_allows_nonfatal_scan_completion)

    assert "clamav_controller.clamav_database_args(self)" in database_source
    assert (
        "clamav_controller.clamav_allows_nonfatal_scan_completion(" in nonfatal_source
    )


def test_clamav_quickscan_button_and_wrapper_are_wired():
    source = inspect.getsource(build_security_tabs)
    wrapper_source = inspect.getsource(App.configure_clamav_quickscan_paths)

    assert 'text=app.tr("clamav_btn_quick_paths", "Schnellscan-Pfade")' in source
    assert "command=app.configure_clamav_quickscan_paths" in source
    assert "clamav_controller.clamav_configure_quickscan_paths_dialog(self)" in (
        wrapper_source
    )
