"""Local handover from real Tk controls using only synthetic output."""

import tkinter as tk
from tkinter import ttk
from unittest.mock import Mock

import pytest

from netmon.app import App
from netmon.features import chad_controller
from netmon.ui.tabs import log_tab, system_logs_view, tools_tabs
from netmon.ui.tabs.system_files_view import SystemFilesView


@pytest.fixture
def buttons(monkeypatch):
    root = tk.Tk()
    app = App.__new__(App)
    app.tk, app._w, app.children = root.tk, root._w, root.children
    app.lang = {}
    app.settings = {}
    app.nb = ttk.Notebook(root)
    app.nb.pack(fill="both", expand=True)
    app.dep_installer_button_var = tk.StringVar(root)
    app.var_auto_log_clear = tk.BooleanVar(root)
    app.add_tooltip = Mock()
    app._restore_log_overlay_from_config = Mock()
    app._on_log_overlay_resize = Mock()
    app.chad_enabled_var = tk.BooleanVar(root, True)
    app.chad_analysis_source_var = tk.StringVar(root)
    app.chad_analysis_status_var = tk.StringVar(root)
    app.chad_output_filter_var = tk.StringVar(root, "Alles")
    app.chad_analysis_current_prompt = "old prompt"
    app.chad_output_entries = []
    app.ai_online_service = None
    notices = Mock()
    monkeypatch.setattr(chad_controller.messagebox, "showinfo", notices)
    monkeypatch.setattr(
        system_logs_view.system_logs, "read_source", lambda *_: (True, "fixture")
    )
    try:
        log_tab.build_log_tab(app)
        app.tab_chad_analysis = ttk.Frame(app.nb)
        app.nb.add(app.tab_chad_analysis, text="Chad")
        app.chad_analysis_text = tk.Text(app.tab_chad_analysis)
        app.chad_analysis_text.pack()
        app.text.insert("end", "unselected-one\nWarning selected-demo\nunselected-two")
        root.update()
        yield root, app, notices
    finally:
        root.destroy()


def test_log_selection_and_select_all(buttons):
    root, app, notices = buttons
    app.text.tag_add("sel", "2.0", "2.end")
    app.chad_output_filter_var.set("Nur Antworten")
    app.btn_log_chad.invoke()
    assert app.nb.select() == str(app.tab_chad_analysis)
    prompt = app.chad_analysis_current_prompt
    assert "System- und NetMon-Logs" in prompt
    assert "selected-demo" in prompt and "unselected-" not in prompt
    assert app.chad_output_filter_var.get() == "Alles"
    assert prompt in app.chad_analysis_text.get("1.0", "end")
    app.nb.select(app.tab_log)
    root.update()
    app.text.focus_force()
    root.update()
    app.text.event_generate("<Control-KeyPress-a>")
    root.update()
    assert app.text.get("sel.first", "sel.last") == app.text.get("1.0", "end-1c")
    app.btn_log_chad.invoke()
    assert "unselected-two" in app.chad_analysis_current_prompt
    notices.assert_not_called()


def test_invalid_selection_disarms_previous_prompt_and_keeps_history(buttons):
    _, app, notices = buttons
    app.chad_output_entries.append({"title": "Previous", "text": "old prompt"})
    app.chad_pending_files = ["attachment"]
    app.btn_log_chad.invoke()
    assert app.nb.select() == str(app.tab_log)
    assert app.chad_analysis_current_prompt == ""
    assert app.chad_output_entries == [{"title": "Previous", "text": "old prompt"}]
    assert app.chad_pending_files == ["attachment"]
    assert "markieren" in notices.call_args.args[1]
    assert not chad_controller.copy_prompt_and_open_chatgpt(app)


@pytest.mark.parametrize("file", [False, True])
def test_disabled_handover_keeps_preview_for_retry(buttons, file):
    _, app, notices = buttons
    if file:
        view = SystemFilesView(app, app.nb)
        view.selected_path = "/example"
        view._show_text("Warning selected-demo")
    else:
        view = app.system_logs_view
        view.raw_text = "Warning selected-demo"
        view._render()
    actions = view.text_actions
    preview = actions.open_preview()
    app.chad_enabled_var.set(False)
    preview.hand_over()
    assert "deaktiviert" in notices.call_args.args[1]
    assert app.chad_analysis_current_prompt == ""
    assert not app.chad_output_entries
    assert "fehlgeschlagen" in actions.status.get()
    assert preview.winfo_exists()
    app.chad_enabled_var.set(True)
    preview.hand_over()
    assert actions.preview is None
    assert "übergeben" in actions.status.get()
    assert len(app.chad_output_entries) == 1
    assert "selected-demo" in app.chad_analysis_current_prompt


def test_disabled_auto_switch_keeps_source_visible_and_confirms(buttons):
    _, app, notices = buttons
    app.settings["auto_switch_to_chad"] = False
    app.chad_output_filter_var.set("Nur Ergebnisse")
    assert app.prepare_chad_analysis("DNS-Analyse", "Warning demo")
    assert app.chad_output_filter_var.get() == "Nur Ergebnisse"
    assert app.nb.select() == str(app.tab_log)
    assert "Chad" in notices.call_args.args[1]
    assert "Warning demo" in app.chad_analysis_current_prompt


def test_empty_actions_show_feedback_without_opening_chad(buttons):
    root, app, notices = buttons
    app.trace_target = tk.StringVar(root)
    app.trace_summary_var = tk.StringVar(root, "Trace summary cleared.")
    app.trace_last_output = "  "
    app.iftop_text = tk.Text(root)
    app.htop_text = tk.Text(root)
    app.htop_table = ttk.Treeview(root)
    app.conn_table = ttk.Treeview(root)
    app.log = Mock()
    for action in (
        app.prepare_trace_chad_analysis,
        app.prepare_iftop_chad_analysis,
        app.prepare_htop_chad_analysis,
        app.prepare_selected_htop_process_chad_analysis,
        app.analyze_connections_with_chad,
        app.analyze_lynis_issues_with_chad,
        app.analyze_path_guard_with_chad,
        app.analyze_process_guard_with_chad,
        app.analyze_selected_process_guard_with_chad,
        app.analyze_selected_startup_entry_with_chad,
        app.analyze_startup_guard_changes_with_chad,
        app.analyze_roots_baseline_guard_with_chad,
        app.explain_selected_roots_baseline_guard_change,
    ):
        notices.reset_mock()
        app.chad_analysis_current_prompt = "old prompt"
        action()
        notices.assert_called_once()
        assert app.chad_analysis_current_prompt == "", action
        assert app.nb.select() == str(app.tab_log)
    for title in ("DNS-Analyse", "MTR analysis", "Nmap analysis"):
        assert not app.prepare_chad_analysis(title, " \n ", show_preview=True)
    assert not app.chad_output_entries


def test_tool_placeholders_are_not_measurements(buttons):
    root, _, _ = buttons
    widget = tk.Text(root)
    widget.insert("end", "Starting...", "no_analysis_data")
    assert not tools_tabs.tool_analysis_text(widget)
    widget.delete("1.0", "end")
    widget.insert("end", "actual data")
    assert tools_tabs.tool_analysis_text(widget) == "actual data"


def test_whitespace_selection_does_not_expand_to_full_log(buttons):
    _, app, notices = buttons
    view = app.system_logs_view
    view.raw_text = "Warning    private-demo"
    view._render()
    view.text.tag_add("sel", "1.7", "1.11")
    assert view.open_chad_preview() is None
    assert "Kein Log-Text" in view.status_var.get()
    assert app.chad_analysis_current_prompt == ""
    notices.assert_not_called()
