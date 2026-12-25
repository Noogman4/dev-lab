"""Real Chad layout and last-line visibility under private Xvfb."""

import tkinter as tk
from tkinter import font as tkfont, ttk
from unittest.mock import Mock, call

import pytest

from netmon.app import App
from netmon.features import chad_controller, terminal_dock
from netmon.ui.tabs.chad_tab import bind_chad_fullscreen, build_chad_analysis_content


@pytest.fixture
def chad_app():
    root = tk.Tk()
    root.geometry("820x480")
    app = App.__new__(App)
    app.tk, app._w, app.children = root.tk, root._w, root.children
    app.lang = {}
    app._app_theme = {}
    app.tooltips_enabled = tk.BooleanVar(master=root, value=False)
    app._tooltips = []
    app.tab_chad_analysis = ttk.Frame(root, padding=10)
    app.tab_chad_analysis.pack(fill="both", expand=True)
    app.chad_enabled_var = tk.BooleanVar(master=root, value=True)
    app.chad_auto_scroll_var = tk.BooleanVar(master=root, value=True)
    for name in (
        "chad_analysis_status_var",
        "chad_dev_filter_status_var",
        "chad_online_status_var",
        "chad_chat_status_var",
        "chad_analysis_source_var",
    ):
        setattr(app, name, tk.StringVar(master=root, value="Status fixture"))
    app.chad_output_filter_var = tk.StringVar(master=root, value="Alles")
    app._apply_chad_chat_theme = lambda *args: None
    app._update_chad_controls_state = lambda *args: None
    app.chad_output_entries = []
    try:
        build_chad_analysis_content(app, {})
        yield root, app
    finally:
        root.destroy()


@pytest.mark.parametrize("geometry", ["820x480", "1024x768", "1280x720"])
def test_long_wrapped_analysis_reaches_last_line_with_footer_visible(
    chad_app, geometry
):
    root, app = chad_app
    root.geometry(geometry)
    text = (
        "\n".join(f"{i}: " + "Private wrapped report line. " * 8 for i in range(80))
        + "\nLAST_LINE_VISIBLE_END."
    )
    chad_controller.append_to_chad_output(app, "Chad Antwort: fixture", text)
    root.update()
    widget = app.chad_analysis_text
    widget.see("end")
    root.update()
    assert text in widget.get("1.0", "end")
    assert widget.yview()[1] == 1.0
    line = widget.dlineinfo("end-1c")
    assert line is not None
    assert line[1] >= 0
    assert line[1] + line[3] <= widget.winfo_height()
    assert (
        widget.winfo_rooty() + widget.winfo_height()
        <= root.winfo_rooty() + root.winfo_height()
    )


def test_fullscreen_keeps_chad_content_and_restores_netmon_view(chad_app, monkeypatch):
    root, app = chad_app
    app.tab_chad_analysis.destroy()
    app.page_canvas = canvas = tk.Canvas(root, highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scrollbar.pack(side="right", fill="y")
    app.page = page = ttk.Frame(canvas)
    app.page_window = canvas.create_window((0, 0), window=page, anchor="nw")
    canvas.bind(
        "<Configure>",
        lambda event: canvas.itemconfigure(app.page_window, width=event.width),
    )
    page.bind(
        "<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    page.columnconfigure(0, minsize=90)
    page.columnconfigure(1, weight=1)
    header, left, bottom = (ttk.Frame(page, height=60) for _ in range(3))
    header.grid(row=0, columnspan=2, sticky="ew")
    left.grid(row=1, column=0, sticky="ns")
    bottom.grid(row=2, columnspan=2, sticky="ew")
    area = ttk.Frame(page)
    area.grid(row=1, column=1, sticky="nsew")
    area.columnconfigure(0, weight=4, minsize=580)
    area.columnconfigure(1, weight=1, minsize=100)
    area.rowconfigure(0, weight=1)
    sidebar = ttk.Frame(area)
    sidebar.grid(row=0, column=1, sticky="nsew")
    app.main_work_area = ttk.Frame(area)
    app.main_work_area.grid(row=0, column=0, sticky="nsew")
    app.main_work_area.columnconfigure(0, weight=1)
    app.main_work_area.rowconfigure(0, weight=1)
    app.nb = ttk.Notebook(app.main_work_area)
    app.nb.grid(sticky="nsew")
    app.tab_chad_analysis = ttk.Frame(app.nb, padding=10)
    app.nb.add(app.tab_chad_analysis, text="Chad")
    other_tab = ttk.Frame(app.nb)
    app.nb.add(other_tab, text="System")
    build_chad_analysis_content(app, {})
    fullscreen_attributes = Mock(side_effect=root.attributes)
    monkeypatch.setattr(root, "attributes", fullscreen_attributes)
    panels = (header, left, sidebar, bottom)
    bind_chad_fullscreen(app, panels=panels, page_scroll=scrollbar)
    root.update()

    editor = app.chad_chat_input
    editor.insert("1.0", "Mein Entwurf")
    chad_controller.append_to_chad_output(app, "Chad Antwort", "Verlauf bleibt")
    output = app.chad_analysis_text
    history = output.get("1.0", "end")
    button = app.btn_chad_fullscreen
    button.invoke()
    root.update()
    fullscreen_attributes.assert_has_calls(
        [call("-fullscreen"), call("-fullscreen", True)]
    )
    assert button.cget("text") == "Vollbild beenden"
    assert all(not panel.winfo_ismapped() for panel in panels)
    assert not scrollbar.winfo_ismapped()
    assert int(canvas.itemcget(app.page_window, "height")) == canvas.winfo_height()
    assert app.nb.cget("style") == "ChadFullscreen.TNotebook"
    assert output.winfo_ismapped()

    editor.focus_force()
    root.update()
    assert editor.winfo_ismapped()
    assert root.focus_get() == editor
    editor.event_generate("<Escape>")
    root.update()
    assert button.cget("text") == "Vollbild"
    assert all(panel.winfo_ismapped() for panel in panels)
    assert scrollbar.winfo_ismapped()
    assert app.nb.cget("style") == ""
    assert page.columnconfigure(0)["minsize"] == 90
    assert int(canvas.itemcget(app.page_window, "height")) == 0
    assert editor.get("1.0", "end-1c") == "Mein Entwurf"
    assert output.get("1.0", "end") == history

    button.invoke()
    button.invoke()
    root.update()
    assert button.cget("text") == "Vollbild"
    button.invoke()
    app.nb.select(other_tab)
    root.update()
    assert app.nb.select() == str(other_tab)
    assert all(panel.winfo_ismapped() for panel in panels)

    open_terminal = Mock()
    monkeypatch.setattr(terminal_dock, "open_terminal", open_terminal)
    app.nb.select(app.tab_chad_analysis)
    root.update()
    shortcut = app.btn_chad_analysis_mode
    assert shortcut.winfo_rootx() == button.winfo_rootx()
    assert shortcut.winfo_width() == button.winfo_width()
    assert shortcut.winfo_rooty() > button.winfo_rooty()
    shortcut.invoke()
    root.update()
    open_terminal.assert_called_once_with(app, "docked")
    open_terminal.reset_mock()

    def open_from_normal_view(selected_app, mode):
        assert selected_app is app
        assert mode == "docked"
        assert button.cget("text") == "Vollbild"
        assert all(panel.winfo_manager() == "grid" for panel in panels)

    open_terminal.side_effect = open_from_normal_view
    button.invoke()
    assert button.cget("text") == "Vollbild beenden"
    shortcut.invoke()
    root.update()
    open_terminal.assert_called_once_with(app, "docked")
    assert editor.get("1.0", "end-1c") == "Mein Entwurf"


def test_output_zoom_scales_chat_and_restores_saved_size(chad_app, tmp_path):
    root, app = chad_app
    app.settings = {}
    app.netmon_config_dir = tmp_path
    app.netmon_config_path = tmp_path / "netmon.json"

    def buttons():
        return {
            button.cget("text"): button
            for button in app.chad_view_controls.winfo_children()
        }

    def font_size(name):
        return tkfont.nametofont(str(name), root=root).cget("size")

    def reopen_tab():
        app.settings = {}
        app.load_settings()
        for child in app.tab_chad_analysis.winfo_children():
            child.destroy()
        build_chad_analysis_content(app, {})

    root.update()
    zoom = buttons()
    minus, plus, reset = (zoom[label] for label in ("A−", "A+", "100 %"))
    fullscreen = zoom["Vollbild"]
    assert minus.winfo_rootx() > app.chad_analysis_text.winfo_rootx()
    assert reset.winfo_rootx() + reset.winfo_width() <= fullscreen.winfo_rootx()
    assert minus.winfo_width() == plus.winfo_width() == reset.winfo_width()
    assert minus.winfo_height() == plus.winfo_height() == reset.winfo_height()
    assert minus.winfo_rooty() == fullscreen.winfo_rooty()
    assert fullscreen.winfo_rooty() < app.btn_chad_browser.winfo_rooty()
    assert reset.instate(("disabled",))

    output = app.chad_analysis_text
    body = output.cget("font")
    header = output.tag_cget("chat_assistant_header", "font")
    base_body, base_header = font_size(body), font_size(header)
    input_font = app.chad_chat_input.cget("font")
    viewport_height = output.master.winfo_reqheight()
    chad_controller.append_to_chad_output(
        app, "Chad Antwort: fixture", "# Dienst `syslog.service`\n\nPrüfe `ExecStart=`."
    )
    transcript = output.get("1.0", "end")
    heading_code = output.tag_cget("chad_md_code_1", "font")
    inline_code = output.tag_cget("chad_md_code", "font")
    base_heading_code, base_inline_code = font_size(heading_code), font_size(
        inline_code
    )
    assert base_heading_code == font_size(output.tag_cget("chad_md_heading_1", "font"))
    assert base_inline_code == font_size(output.tag_cget("chad_md_body", "font"))

    plus.invoke()
    assert app.settings["chad_output_zoom"] == 115
    assert not plus.instate(("disabled",))
    plus.invoke()
    assert plus.instate(("disabled",))
    assert app.settings["chad_output_zoom"] == 130
    assert font_size(body) == round(base_body * 1.3)
    assert font_size(header) == round(base_header * 1.3)
    assert font_size(heading_code) == round(base_heading_code * 1.3)
    assert font_size(inline_code) == round(base_inline_code * 1.3)
    assert output.get("1.0", "end") == transcript
    assert app.chad_chat_input.cget("font") == input_font
    root.update()
    assert output.master.winfo_reqheight() == viewport_height

    minus.invoke()
    assert app.settings["chad_output_zoom"] == 115
    reopen_tab()
    assert font_size(app.chad_analysis_text.cget("font")) == round(
        base_body * 115 / 100
    )

    app.settings["chad_output_zoom"] = 190
    app.save_settings(log_success=False)
    reopen_tab()
    assert font_size(app.chad_analysis_text.cget("font")) == round(base_body * 1.3)
    assert buttons()["A+"].instate(("disabled",))

    zoom = buttons()
    zoom["100 %"].invoke()
    assert font_size(app.chad_analysis_text.cget("font")) == base_body
    assert zoom["100 %"].instate(("disabled",))
    zoom["A−"].invoke()
    assert zoom["A−"].instate(("disabled",))
    assert app.settings["chad_output_zoom"] == 85
