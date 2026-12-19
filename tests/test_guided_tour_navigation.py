"""Exercise tour targets in the real Tk notebooks, without running tour actions."""

import json
import os
from pathlib import Path
import subprocess
import threading
import time
from tkinter import ttk
from unittest.mock import Mock

import pytest

from netmon.app import App
from netmon.main import _temporary_app_smoke_patches, _cancel_pending_after_callbacks


def _notebooks(parent):
    for child in parent.winfo_children():
        if isinstance(child, ttk.Notebook):
            yield child
        yield from _notebooks(child)


def _check_popup(app):
    tour = app.guided_tour
    app.return_to_guided_tour_tab()
    app.guided_tour_launcher_buttons["tab-lynis"][0]["button"].invoke()

    def wait_for_step(index):
        deadline = time.monotonic() + 3
        while tour._render_after_id is not None and time.monotonic() < deadline:
            app.update()
            time.sleep(0.01)
        assert tour._render_after_id is None
        assert tour.index == index
        assert tour.popup.winfo_ismapped()
        assert tour.title_var.get() == tour.steps[index]["title"]

    wait_for_step(0)
    for index in range(1, 4):
        tour._tour_next_button.invoke()
        wait_for_step(index)
    assert app.lynis_sections.select() == str(app.tab_lynis_hardening)
    assert tour.marker and all(m.winfo_ismapped() for m in tour.marker)
    tour._tour_prev_button.invoke()
    wait_for_step(2)
    assert app.lynis_sections.select() == str(app.tab_lynis_baseline)
    tour.stop()
    assert not tour.marker and not tour.is_active()


@pytest.mark.parametrize(
    "language,provider,packages", [("de", "api", True), ("en", "chatgpt", False)]
)
def test_tour_navigation(monkeypatch, language, provider, packages):
    if os.getenv("NETMON_TEST_ISOLATED") != "1":
        pytest.skip("Requires private Xvfb and the NetMon isolated test suite")
    # Keep background work, service detection and account access offline.
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda cmd, *a, **kw: subprocess.CompletedProcess(cmd, 1, stdout="", stderr=""),
    )
    monkeypatch.setattr(threading.Thread, "start", lambda self: None)
    is_file = Path.is_file

    def available(path):
        if str(path) in ("/var/lib/dpkg/status", "/usr/bin/apt-get"):
            return packages
        return is_file(path)

    monkeypatch.setattr(Path, "is_file", available)
    with _temporary_app_smoke_patches(App):
        app = App()
        try:
            _cancel_pending_after_callbacks(app)
            app.geometry("1260x960+0+0")
            app.deiconify()
            app.update()
            app.lang = json.loads(
                (
                    Path(__file__).parents[1] / "netmon" / "lang" / f"{language}.json"
                ).read_text()
            )
            controls = app.chad_connection_controls
            controls.provider.set(provider)
            controls._select_provider(persist=False)
            cleanup = app.cleanup_assistant_tab_ui
            assert hasattr(cleanup, "package_residue_tab") == packages
            if packages:
                monkeypatch.setattr(cleanup.package_residue_tab, "open", Mock())
            save = Mock()
            monkeypatch.setattr(cleanup, "_save_settings_safe", save)
            tour = app.guided_tour
            definitions = app._guided_tour_definitions()
            ids = [
                key
                for _, group in app._guided_tour_launcher_specs()
                for key, _ in group
            ]
            assert len(ids) == len(set(ids))
            assert set(ids) == set(definitions) == set(app.guided_tour_launcher_buttons)
            assert "tab-path-guard" in app._guided_tour_full_sequence()
            assert "tab-path-guard" in app.guided_tour_launcher_buttons
            _check_popup(app)
            notebooks = list(_notebooks(app))
            failures = []
            for name in ("quickstart", "full-tour"):
                app.return_to_guided_tour_tab()
                visited = set()
                steps = tour.steps = definitions[name]["steps"]
                for index, step in enumerate(steps):
                    tour.index = index
                    if step.get("prepare"):
                        step["prepare"]()
                    app.update()
                    for key in ("title", "body"):
                        message = tour._resolve_text(step[key])
                        assert message and not message.startswith("tour_"), (
                            name,
                            index,
                            key,
                            message,
                        )
                    if step.get("target") is None:
                        continue
                    target = tour._reveal_target(step)
                    if not tour._target_ready(target):
                        # Like the popup, allow pending geometry events to settle.
                        app.update()
                        target = tour._reveal_target(step)
                    if (
                        not tour._target_ready(target)
                        or target.winfo_rootx() >= app.winfo_width()
                        or target.winfo_rooty() >= app.winfo_height()
                    ):
                        failures.append(
                            (name, index, step["title"], tour._widget_geometry(target))
                        )
                    for notebook in notebooks:
                        if notebook.winfo_ismapped():
                            visited.add(notebook.select())
                if name == "full-tour":
                    missing = [
                        nb.tab(tab, "text")
                        for nb in notebooks
                        for tab in nb.tabs()
                        if tab not in visited
                    ]
                    assert not missing, missing
                else:
                    assert set(app.nb.tabs()) <= visited
            app.update()
            assert controls.provider.get() == provider
            assert not app.system_logs_view.loaded_once
            assert not app.system_files_view.loaded
            save.assert_not_called()
            if packages:
                cleanup.package_residue_tab.open.assert_not_called()
            assert not failures, failures
        finally:
            app.guided_tour.stop()
            _cancel_pending_after_callbacks(app)
            app.destroy()
