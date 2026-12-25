"""Chad tab builder for NetMon."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont, ttk

try:
    from netmon.features import (
        chad_composer,
        chad_controller,
        chad_markdown,
        terminal_dock,
    )
    from netmon.ui.chad_model_selectors import ChadModelSelectors
except ModuleNotFoundError:
    from features import (
        chad_composer,
        chad_controller,
        chad_markdown,
        terminal_dock,
    )
    from ui.chad_model_selectors import ChadModelSelectors


def build_chad_tab(app):
    app.tab_chad_analysis = ttk.Frame(app.nb, padding=10)
    app.nb.add(app.tab_chad_analysis, text=app.tr("tab_chad", "Chad"))
    app.build_chad_analysis_tab()


def bind_chad_fullscreen(app, *, panels, page_scroll):
    canvas = app.page_canvas
    window = canvas.winfo_toplevel()
    page = app.page
    workspace = app.main_work_area
    area = workspace.master
    notebook = app.nb
    focus_style = "ChadFullscreen.TNotebook"
    style = ttk.Style(window)
    style.layout(f"{focus_style}.Tab", [])
    normal_layout = None

    def fit_page(event):
        if normal_layout is not None:
            canvas.itemconfigure(app.page_window, height=event.height)

    def enter_fullscreen():
        nonlocal normal_layout
        if normal_layout is not None or notebook.select() != str(app.tab_chad_analysis):
            return
        columns = [(page, 0), (area, 0), (area, 1), (area, 2), (workspace, 0)]
        hidden = [panel for panel in panels if panel.winfo_manager() == "grid"]
        normal_layout = (
            [(frame, index, frame.columnconfigure(index)) for frame, index in columns],
            page.rowconfigure(1),
            hidden,
            page_scroll.pack_info() if page_scroll.winfo_manager() == "pack" else {},
            notebook.cget("style"),
            canvas.itemcget(app.page_window, "height"),
            canvas.yview()[0],
            window.attributes("-fullscreen"),
        )
        for panel in hidden:
            panel.grid_remove()
        page_scroll.pack_forget()
        for frame, index in columns:
            frame.columnconfigure(index, minsize=0)
        for column in (1, 2):
            area.columnconfigure(column, weight=0, uniform="")
        page.rowconfigure(1, weight=1)
        notebook.configure(style=focus_style)
        canvas.itemconfigure(app.page_window, height=canvas.winfo_height())
        canvas.yview_moveto(0)
        window.attributes("-fullscreen", True)
        app.btn_chad_fullscreen.configure(
            text=app.tr("chad_fullscreen_exit", "Vollbild beenden"),
            command=exit_fullscreen,
        )

    def exit_fullscreen(_event=None):
        nonlocal normal_layout
        if normal_layout is None:
            return None
        columns, row, hidden, scroll, tabs, height, position, fullscreen = normal_layout
        normal_layout = None
        for frame, index, options in columns:
            frame.columnconfigure(index, **options)
        page.rowconfigure(1, **row)
        for panel in hidden:
            panel.grid()
        if scroll:
            page_scroll.pack(**scroll)
        notebook.configure(style=tabs)
        canvas.itemconfigure(app.page_window, height=height)
        window.attributes("-fullscreen", fullscreen)
        app.btn_chad_fullscreen.configure(
            text=app.tr("chad_fullscreen", "Vollbild"), command=enter_fullscreen
        )

        def restore_scroll():
            if normal_layout is None:
                canvas.yview_moveto(position)

        window.after_idle(restore_scroll)
        return "break"

    def show_normal_view_on_tab_change(_event):
        if notebook.select() != str(app.tab_chad_analysis):
            exit_fullscreen()

    def open_analysis_mode():
        exit_fullscreen()
        window.after_idle(lambda: terminal_dock.open_terminal(app, "docked"))

    app.btn_chad_fullscreen.configure(command=enter_fullscreen)
    app.btn_chad_analysis_mode.configure(command=open_analysis_mode)
    canvas.bind("<Configure>", fit_page, add="+")
    notebook.bind("<<NotebookTabChanged>>", show_normal_view_on_tab_change, add="+")
    window.bind("<Escape>", exit_fullscreen, add="+")


def build_chad_analysis_header_and_composer(app):
    """Build the Chad analysis header and message composer."""
    app.tab_chad_analysis.columnconfigure(0, weight=1)
    app.tab_chad_analysis.rowconfigure(2, weight=1)

    top = ttk.Frame(app.tab_chad_analysis)
    top.grid(row=0, column=0, sticky="ew", pady=(0, 3))
    top.columnconfigure(1, weight=1)
    ttk.Label(
        top,
        text=app.tr("chad_title", "Chad Analyse"),
        font=("TkDefaultFont", 12, "bold"),
    ).grid(row=0, column=0, sticky="w")
    ttk.Label(top, textvariable=app.chad_analysis_status_var, width=1).grid(
        row=0, column=1, sticky="ew", padx=(12, 0)
    )
    app.chad_enabled_check = ttk.Checkbutton(
        top,
        text=app.tr("chad_check_enabled", "Chad-Anbindung aktiv"),
        variable=app.chad_enabled_var,
        onvalue=True,
        offvalue=False,
        command=app._update_chad_controls_state,
    )
    app.chad_enabled_check.grid(row=0, column=2, sticky="e")
    app.chad_view_controls = ttk.Frame(top)
    app.chad_view_controls.grid(row=0, column=3, sticky="e", padx=(6, 0))

    ttk.Label(
        app.tab_chad_analysis,
        textvariable=app.chad_dev_filter_status_var,
    ).grid(row=1, column=0, sticky="ew", pady=(0, 3))

    chat_layout = ttk.Frame(app.tab_chad_analysis)
    chat_layout.grid(row=2, column=0, sticky="nsew")
    chat_layout.columnconfigure(0, weight=1)
    chat_layout.rowconfigure(0, weight=1)

    composer_frame = ttk.Frame(chat_layout)
    composer_frame.grid(row=1, column=0, sticky="ew", pady=(6, 3))
    composer_frame.columnconfigure(0, weight=1)
    app.btn_chad_browser = ttk.Button(
        composer_frame,
        text=app.tr("chad_btn_copy_open_chatgpt", "Prompt kopieren & ChatGPT öffnen"),
        command=lambda: chad_controller.copy_prompt_and_open_chatgpt(app),
    )
    app.btn_chad_browser.grid(row=0, column=0, columnspan=2)
    app.btn_chad_online = ttk.Button(
        composer_frame,
        text=app.tr("chad_btn_online_analysis", "Online analysieren"),
        command=app.run_chad_online_analysis,
    )
    app.btn_chad_online.grid(row=0, column=0, sticky="e")

    options = ttk.Frame(composer_frame)
    options.grid(row=1, column=0, sticky="ew", pady=(6, 0))
    options.columnconfigure(0, weight=1)
    selectors = ttk.Frame(options)
    selectors.grid(row=0, column=0, sticky="w")
    app.chad_model_selectors = ChadModelSelectors(app, selectors)
    app.btn_chad_import_file = ttk.Button(
        options,
        text=app.tr("chad_btn_import_file", "Insert file"),
        command=app.import_file_to_chad_chat,
    )
    app.btn_chad_import_file.grid(row=0, column=1, sticky="e", padx=(6, 0))

    composer_input_frame = ttk.Frame(composer_frame)
    composer_input_frame.grid(row=2, column=0, sticky="ew", pady=(6, 0))
    composer_input_frame.columnconfigure(0, weight=1)
    composer_input_frame.rowconfigure(0, weight=1)
    composer_input_scroll = ttk.Scrollbar(composer_input_frame, orient="vertical")
    composer_input_scroll.grid(row=0, column=1, sticky="ns")
    app.chad_chat_input = tk.Text(
        composer_input_frame,
        wrap="word",
        height=3,
        yscrollcommand=composer_input_scroll.set,
    )
    app.chad_chat_input.grid(row=0, column=0, sticky="ew")
    composer_input_scroll.configure(command=app.chad_chat_input.yview)
    app.btn_chad_send = ttk.Button(
        composer_frame,
        text=app.tr("chad_btn_send", "Senden"),
        command=lambda: app.send_chad_chat_message(),
    )
    app.btn_chad_send.grid(row=2, column=1, sticky="se", padx=(6, 0))
    ttk.Label(
        composer_frame,
        text=app.tr("chad_input_hint", "Enter: senden · Shift+Enter: neue Zeile"),
    ).grid(row=3, column=0, sticky="w", pady=(2, 0))
    app.chad_netmon_help_var = tk.BooleanVar(master=composer_frame, value=False)
    app.chad_help_toggle = help_toggle = ttk.Checkbutton(
        composer_frame,
        text=app.tr("chad_netmon_help_toggle", "NetMon-Hilfe einschalten"),
        variable=app.chad_netmon_help_var,
    )
    help_toggle.grid(row=3, column=0, sticky="e", pady=(2, 0))
    app.add_tooltip(
        help_toggle,
        app.tr(
            "chad_netmon_help_tooltip",
            "Beim Senden einer Frage erhält der ausgewählte KI-Dienst passende Abschnitte aus dem NetMon-Handbuch.",
        ),
    )
    app.attach_copy_paste_context_menu(app.chad_chat_input)
    chad_composer.bind_input(app)
    return chat_layout


def _build_chad_output_zoom(app, body_font, header_font):
    controls = app.chad_view_controls
    zoom_out, zoom_in, reset = (
        ttk.Button(controls, text=label, width=5) for label in ("A−", "A+", "100 %")
    )
    for column, button in enumerate((zoom_out, zoom_in, reset)):
        button.grid(row=0, column=column, padx=(0, 4))
    app.btn_chad_fullscreen = ttk.Button(
        controls, text=app.tr("chad_fullscreen", "Vollbild"), width=17
    )
    app.btn_chad_fullscreen.grid(row=0, column=3)
    app.btn_chad_analysis_mode = ttk.Button(
        controls.master,
        text=app.tr("terminal_dock_open", "Analysemodus"),
        width=app.btn_chad_fullscreen.cget("width"),
    )
    app.btn_chad_analysis_mode.grid(row=1, column=3, sticky="e", pady=(4, 0))

    fonts = [(font, font.cget("size")) for font in (body_font, header_font)]
    saved_zoom = app.__dict__.get("settings", {}).get("chad_output_zoom", 100)
    zoom_levels = range(85, 131, 15)
    zoom = 100

    def apply_zoom(percent, *, save=False):
        nonlocal zoom
        zoom = min(zoom_levels, key=lambda level: abs(level - percent))
        for font, size in fonts:
            font.configure(size=round(size * zoom / 100))
        chad_markdown.set_zoom(app.chad_analysis_text, zoom)
        zoom_out.state(("disabled" if zoom == zoom_levels[0] else "!disabled",))
        zoom_in.state(("disabled" if zoom == zoom_levels[-1] else "!disabled",))
        reset.state(("disabled" if zoom == 100 else "!disabled",))
        if save:
            app.settings["chad_output_zoom"] = zoom
            app.save_settings(log_success=False)

    zoom_out.configure(command=lambda: apply_zoom(zoom - zoom_levels.step, save=True))
    zoom_in.configure(command=lambda: apply_zoom(zoom + zoom_levels.step, save=True))
    reset.configure(command=lambda: apply_zoom(100, save=True))
    apply_zoom(saved_zoom if type(saved_zoom) is int else 100)


def build_chad_analysis_output(app, chat_layout, light_theme) -> None:
    """Build the Chad output controls, analysis text and chat tags."""
    output_frame = ttk.Frame(chat_layout)
    output_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 2))
    output_frame.columnconfigure(0, weight=1)
    output_frame.rowconfigure(1, weight=1)
    output_head = ttk.Frame(output_frame)
    output_head.grid(row=0, column=0, sticky="ew", pady=(0, 3))
    output_head.columnconfigure(1, weight=1)
    ttk.Label(
        output_head,
        text=app.tr("chad_group_output", "Ausgabe / Analyse / Chatverlauf"),
    ).grid(row=0, column=0, sticky="w")

    output_controls = ttk.Frame(output_head)
    output_controls.grid(row=0, column=2, sticky="e")
    for attr_name, key, fallback, command, width, padding in (
        (
            "btn_chad_clear",
            "chad_btn_clear_analysis",
            "Analyse leeren",
            app.clear_chad_analysis,
            14,
            (0, 18),
        ),
        (
            "btn_chad_save_analysis",
            "chad_btn_save_analysis",
            "Analyse sichern",
            app.save_chad_analysis_to_file,
            13,
            (0, 6),
        ),
        (
            "btn_chad_load_analysis",
            "chad_btn_load_analysis",
            "Analyse einlesen",
            app.load_chad_analysis_from_file,
            14,
            (0, 6),
        ),
    ):
        button = ttk.Button(
            output_controls,
            text=app.tr(key, fallback),
            command=command,
            width=width,
        )
        button.pack(side="right", padx=padding)
        setattr(app, attr_name, button)

    app.chad_output_filter_combo = ttk.Combobox(
        output_controls,
        textvariable=app.chad_output_filter_var,
        state="readonly",
        width=18,
        values=[
            app.tr("chad_filter_all", "Alles"),
            app.tr("chad_filter_answers", "Nur Antworten"),
            app.tr("chad_filter_results", "Results only"),
        ],
    )
    app.chad_output_filter_combo.pack(side="right", padx=(0, 8))
    app.chad_output_filter_combo.bind(
        "<<ComboboxSelected>>",
        lambda _event: chad_controller.refresh_chad_output_view(app),
    )
    ttk.Label(
        output_controls,
        text=app.tr("chad_filter_label", "Filter:"),
    ).pack(side="right", padx=(0, 6))

    analysis_body = ttk.Frame(output_frame)
    analysis_body.grid(row=1, column=0, sticky="nsew")
    analysis_body.columnconfigure(0, weight=1)
    analysis_body.rowconfigure(0, weight=1)
    analysis_text_frame = ttk.Frame(analysis_body)
    analysis_text_frame.grid(row=0, column=0, sticky="nsew")
    analysis_text_frame.columnconfigure(0, weight=1)
    analysis_text_frame.rowconfigure(0, weight=1)
    analysis_scroll = ttk.Scrollbar(analysis_text_frame, orient="vertical")
    analysis_scroll.grid(row=0, column=1, sticky="ns")
    app.chad_analysis_text = output = tk.Text(
        analysis_text_frame,
        wrap="word",
        height=18,
        yscrollcommand=analysis_scroll.set,
    )
    app.chad_analysis_text.grid(row=0, column=0, sticky="nsew")
    analysis_scroll.configure(command=app.chad_analysis_text.yview)

    # Keep the output viewport's requested size independent of text zoom.
    analysis_text_frame.configure(
        width=output.winfo_reqwidth() + analysis_scroll.winfo_reqwidth(),
        height=output.winfo_reqheight(),
    )
    analysis_text_frame.grid_propagate(False)

    body_font = tkfont.Font(root=output, font=output.cget("font"))
    header_font = tkfont.Font(root=output, font=("TkDefaultFont", 10, "bold"))
    output.configure(font=body_font)

    def activate_analysis_scroll(_event=None):
        try:
            app.chad_analysis_text.focus_force()
        except Exception:
            pass

    app.chad_analysis_text.bind("<Button-1>", activate_analysis_scroll, add="+")
    for tag_name in (
        "chat_user_header",
        "chat_assistant_header",
        "chat_system_header",
    ):
        app.chad_analysis_text.tag_configure(
            tag_name,
            font=header_font,
            spacing1=8,
            spacing3=2,
        )
    for tag_name in (
        "chat_user_body",
        "chat_assistant_body",
        "chat_system_body",
    ):
        app.chad_analysis_text.tag_configure(
            tag_name,
            lmargin1=14,
            lmargin2=14,
            spacing3=6,
        )
    app.chad_analysis_text.tag_configure("chat_spacer", spacing3=4)
    app._apply_chad_chat_theme(app._app_theme or light_theme)
    app.chad_analysis_text.configure(state="disabled")
    _build_chad_output_zoom(app, body_font, header_font)


def build_chad_analysis_footer(app, chat_layout) -> None:
    """Build the Chad analysis status footer."""
    footer_frame = ttk.Frame(chat_layout)
    footer_frame.grid(row=2, column=0, sticky="ew")
    app.btn_chad_take_analysis = None
    app.btn_chad_copy = None
    app.btn_chad_top = None
    app.btn_chad_bottom = None
    app.chad_auto_scroll_check = None
    status_row = ttk.Frame(footer_frame)
    status_row.pack(fill="x", pady=(0, 2))
    for status_var, padding in (
        (app.chad_online_status_var, None),
        (app.chad_chat_status_var, (16, 0)),
        (app.chad_analysis_status_var, (16, 0)),
    ):
        label = ttk.Label(status_row, textvariable=status_var)
        if padding is None:
            label.pack(side="left")
        else:
            label.pack(side="left", padx=padding)
    ttk.Label(
        footer_frame,
        textvariable=app.chad_analysis_source_var,
    ).pack(anchor="w")


def build_chad_analysis_content(app, light_theme) -> None:
    """Build all content for the Chad analysis tab."""
    chat_layout = build_chad_analysis_header_and_composer(app)
    build_chad_analysis_output(app, chat_layout, light_theme)
    build_chad_analysis_footer(app, chat_layout)
    app._update_chad_controls_state()
