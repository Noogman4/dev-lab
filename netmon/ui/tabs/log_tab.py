"""Log tab builder for NetMon."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


def build_log_tab(app):
    app.tab_log = ttk.Frame(app.nb, padding=10)
    app.nb.add(app.tab_log, text=app.tr("tab_log", "Log"))

    # Two sub-tabs: NetMon's own log (unchanged) and read-only system logs.
    app.log_subtabs = ttk.Notebook(app.tab_log)
    app.log_subtabs.pack(fill="both", expand=True)
    app.tab_log_netmon = ttk.Frame(app.log_subtabs)
    app.log_subtabs.add(app.tab_log_netmon, text=app.tr("tab_log_netmon", "NetMon"))
    page = app.tab_log_netmon

    log_bar = ttk.Frame(page)
    log_bar.pack(fill="x", pady=(0, 8))
    app.btn_log_clear = ttk.Button(
        log_bar,
        text=app.tr("btn_clear_log", "Clear log"),
        command=app.clear_log,
    )
    app.btn_log_clear.pack(side="right")
    app.btn_log_chad = ttk.Button(
        log_bar,
        text=app.tr("btn_analyze_with_chad", "Analyze with Chad"),
        command=app.prepare_log_selection_chad_analysis,
    )
    app.btn_log_chad.pack(side="left")
    app.add_tooltip(
        app.btn_log_chad,
        app.tr(
            "tooltip_log_chad_selected",
            "Prepares only the currently selected log text locally for the Chad analysis tab.",
        ),
    )
    app.log_overlay_controls = tk.Frame(
        log_bar, bg="#ffffff", bd=0, highlightthickness=0
    )
    app.log_overlay_controls.pack(side="left", padx=(8, 0))

    app.btn_log_overlay_load = ttk.Button(
        app.log_overlay_controls,
        text=app.tr("log_overlay_select_image", "Select image"),
        command=app.choose_log_overlay_image,
    )
    app.btn_log_overlay_load.pack(side="left")
    app.add_tooltip(
        app.btn_log_overlay_load,
        app.tr(
            "tooltip_log_overlay_select_image",
            "Opens the selection area for overlay images and keeps it open until you close it manually.",
        ),
    )

    app.log_overlay_toggle_text = tk.StringVar(
        value=app.tr("log_overlay_button_image", "Bild")
    )
    app.btn_log_overlay_toggle = ttk.Button(
        app.log_overlay_controls,
        textvariable=app.log_overlay_toggle_text,
        command=app.toggle_log_overlay,
    )
    app.btn_log_overlay_toggle.pack(side="left", padx=(6, 0))
    app.add_tooltip(
        app.btn_log_overlay_toggle,
        app.tr(
            "tooltip_log_overlay_toggle",
            "Switches between the normal log and the full image overlay.",
        ),
    )

    app.btn_preflight_recheck = ttk.Button(
        log_bar,
        text=app.tr("btn_preflight_recheck", "Re-run preflight"),
        command=app.preflight_recheck,
    )
    app.btn_preflight_recheck.pack(side="right", padx=(0, 8))
    app.add_tooltip(
        app.btn_preflight_recheck,
        app.tr(
            "tooltip_preflight_recheck",
            "Runs tool detection again and refreshes enabled buttons immediately.",
        ),
    )
    app.btn_dependency_installer = ttk.Button(
        log_bar,
        textvariable=app.dep_installer_button_var,
        command=app.open_dependency_installer,
    )
    app.btn_dependency_installer.pack(side="right", padx=(0, 8))

    app.log_view_frame = tk.Frame(page, bg="#ffffff", highlightthickness=0)
    app.log_view_frame.pack(fill="both", expand=True)
    app.log_view_frame.grid_rowconfigure(0, weight=1)
    app.log_view_frame.grid_columnconfigure(0, weight=1)

    log_scroll_y = ttk.Scrollbar(app.log_view_frame, orient="vertical")
    log_scroll_x = ttk.Scrollbar(app.log_view_frame, orient="horizontal")

    app.text = tk.Text(
        app.log_view_frame,
        wrap="none",
        font=("Courier", 11),
        foreground="#000000",
        background="#ffffff",
        insertbackground="#000000",
        yscrollcommand=log_scroll_y.set,
        xscrollcommand=log_scroll_x.set,
    )
    app.text.grid(row=0, column=0, sticky="nsew")
    log_scroll_y.config(command=app.text.yview)
    log_scroll_x.config(command=app.text.xview)
    log_scroll_y.grid(row=0, column=1, sticky="ns")
    log_scroll_x.grid(row=1, column=0, sticky="ew")
    app.text.configure(cursor="xterm")
    app.text.bind("<Key>", lambda _e: "break")
    app.text.bind("<<Paste>>", lambda _e: "break")
    app.text.bind("<<Cut>>", lambda _e: "break")

    def select_all_log(_event):
        app.text.tag_add("sel", "1.0", "end-1c")
        return "break"

    app.text.bind("<Control-a>", select_all_log)
    app.text.bind("<Control-A>", select_all_log)
    app.attach_chad_context_menu(app.text, "NetMon Log Analyse")

    app.log_overlay_frame = tk.Frame(
        app.log_view_frame, bg="#111111", highlightthickness=0
    )
    app.log_overlay_label = tk.Label(
        app.log_overlay_frame,
        bg="#111111",
        anchor="center",
        justify="center",
    )
    app.log_overlay_label.pack(fill="both", expand=True)

    app.log_overlay_name_var = tk.StringVar(value="")
    app.log_overlay_name_badge = tk.Label(
        app.log_view_frame,
        textvariable=app.log_overlay_name_var,
        fg="#f5f5f5",
        bg="#151515",
        padx=10,
        pady=3,
        relief="flat",
        highlightthickness=1,
        highlightbackground="#333333",
        font=("TkDefaultFont", 10, "bold"),
    )

    app.log_overlay_picker_frame = tk.Frame(
        app.log_view_frame,
        bg="#0f0f0f",
        highlightthickness=1,
        highlightbackground="#2a2a2a",
    )
    app.log_overlay_picker_title = tk.Label(
        app.log_overlay_picker_frame,
        text=app.tr("log_overlay_picker_title", "Select image for overlay"),
        fg="#e6e6e6",
        bg="#0f0f0f",
        anchor="w",
    )
    app.log_overlay_picker_title.pack(fill="x", padx=8, pady=(6, 4))

    picker_list_frame = tk.Frame(app.log_overlay_picker_frame, bg="#0f0f0f")
    picker_list_frame.pack(fill="both", expand=True, padx=8)
    picker_list_scroll = ttk.Scrollbar(picker_list_frame, orient="vertical")
    picker_list_scroll.pack(side="right", fill="y")
    app.log_overlay_picker_list = tk.Listbox(
        picker_list_frame,
        height=8,
        exportselection=False,
        activestyle="none",
        bg="#1a1a1a",
        fg="#f0f0f0",
        selectbackground="#2d4f7c",
        selectforeground="#ffffff",
        relief="flat",
        highlightthickness=1,
        highlightbackground="#3a3a3a",
        yscrollcommand=picker_list_scroll.set,
    )
    app.log_overlay_picker_list.pack(side="left", fill="both", expand=True)
    picker_list_scroll.configure(command=app.log_overlay_picker_list.yview)
    app.log_overlay_picker_list.bind(
        "<<ListboxSelect>>", app._on_log_overlay_picker_select
    )

    app.log_overlay_picker_actions = tk.Frame(
        app.log_overlay_picker_frame,
        bg="#0f0f0f",
        bd=0,
    )
    app.log_overlay_picker_actions.pack(fill="x", padx=8, pady=(6, 8))

    app.btn_log_overlay_picker_folder = ttk.Button(
        app.log_overlay_picker_actions,
        text=app.tr("log_overlay_picker_folder", "Folder..."),
        command=app._choose_log_overlay_folder,
    )
    app.btn_log_overlay_picker_folder.pack(side="left")

    app.btn_log_overlay_picker_prev = ttk.Button(
        app.log_overlay_picker_actions,
        text="◀",
        width=3,
        command=lambda: app._step_log_overlay_selection(-1),
    )
    app.btn_log_overlay_picker_prev.pack(side="left", padx=(6, 0))

    app.btn_log_overlay_picker_next = ttk.Button(
        app.log_overlay_picker_actions,
        text="▶",
        width=3,
        command=lambda: app._step_log_overlay_selection(1),
    )
    app.btn_log_overlay_picker_next.pack(side="left", padx=(4, 0))

    app.btn_log_overlay_picker_close = ttk.Button(
        app.log_overlay_picker_actions,
        text=app.tr("log_overlay_picker_close", "Close selection"),
        command=app.close_log_overlay_picker,
    )
    app.btn_log_overlay_picker_close.pack(side="right")

    app.log_view_frame.bind("<Configure>", app._on_log_overlay_resize)
    app._restore_log_overlay_from_config()

    log_footer = ttk.Frame(page)
    log_footer.pack(fill="x", pady=(8, 0))

    app.chk_log_auto_clear = ttk.Checkbutton(
        log_footer,
        text=app.tr("settings_auto_log_clear", "Clear log automatically on startup"),
        variable=app.var_auto_log_clear,
    )
    app.chk_log_auto_clear.pack(side="right")
    app.add_tooltip(
        app.chk_log_auto_clear,
        app.tr(
            "tooltip_log_auto_clear",
            "Uses the same setting as in Setup and clears the runtime log on startup.",
        ),
    )

    try:
        from netmon.ui.tabs.system_files_view import SystemFilesView
        from netmon.ui.tabs.system_logs_view import build_system_logs_view
    except ModuleNotFoundError:  # legacy flat layout
        from ui.tabs.system_files_view import SystemFilesView
        from ui.tabs.system_logs_view import build_system_logs_view

    app.tab_log_system = ttk.Frame(app.log_subtabs)
    app.log_subtabs.add(
        app.tab_log_system, text=app.tr("tab_log_system", "System-Logs")
    )
    system_tabs = ttk.Notebook(app.tab_log_system)
    system_tabs.pack(fill="both", expand=True)
    view = build_system_logs_view(app, system_tabs)
    files = SystemFilesView(app, system_tabs)
    app.system_files_view = files
    system_tabs.add(view.frame, text=app.tr("tab_system_log_entries", "Protokolle"))
    system_tabs.add(files.frame, text=app.tr("tab_system_files", "Systemdateien"))

    def _subtab_changed(_event=None):
        tour = vars(app).get("guided_tour")
        if tour is not None and tour.is_active():
            # Selecting a page for a tour must not load logs or system files.
            return
        try:
            if app.log_subtabs.select() == str(app.tab_log_system):
                if system_tabs.select() == str(files.frame):
                    files.on_shown()
                else:
                    view.on_shown()
        except tk.TclError:
            pass

    app.log_subtabs.bind("<<NotebookTabChanged>>", _subtab_changed, add="+")
    system_tabs.bind("<<NotebookTabChanged>>", _subtab_changed, add="+")
