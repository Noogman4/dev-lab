"""Real Chad layout and last-line visibility under private Xvfb."""

import tkinter as tk
from tkinter import font as tkfont, ttk

import pytest

from netmon.app import App
from netmon.features import chad_controller
from netmon.ui.tabs.chad_tab import build_chad_analysis_content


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


def test_output_zoom_scales_chat_and_restores_saved_size(chad_app, tmp_path):
    root, app = chad_app
    app.settings = {}
    app.netmon_config_dir = tmp_path
    app.netmon_config_path = tmp_path / "netmon.json"

    def buttons():
        composer = app.btn_chad_browser.master
        zoom_frame = next(
            widget
            for widget in composer.grid_slaves(row=0, column=0)
            if isinstance(widget, ttk.Frame)
        )
        return {button.cget("text"): button for button in zoom_frame.winfo_children()}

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
    assert minus.winfo_rootx() == app.chad_analysis_text.winfo_rootx()
    assert (
        reset.winfo_rootx() + reset.winfo_width() < app.btn_chad_browser.winfo_rootx()
    )
    assert minus.winfo_height() == plus.winfo_height() == reset.winfo_height()
    assert minus.winfo_rooty() == app.btn_chad_browser.winfo_rooty()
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
