"""System connectivity check control for Setup → General."""

import tkinter as tk
from queue import Empty, SimpleQueue
from tkinter import ttk

from ...services import networkmanager_connectivity as connectivity


def build_connectivity_check(app, panel):
    enabled = tk.BooleanVar(master=panel)
    status = tk.StringVar(
        master=panel,
        value=app.tr("settings_connectivity_loading", "Reading system setting…"),
    )
    address = tk.StringVar(master=panel)
    results = SimpleQueue()
    refresh_job = receive_job = None
    last_error = None
    change_after_read = None
    info_window = None

    messages = {
        "unavailable": (
            "settings_connectivity_unavailable",
            "NetworkManager or the system bus is unavailable.",
        ),
        "not_configured": (
            "settings_connectivity_not_configured",
            "NetworkManager has no connectivity check configured.",
        ),
        "denied": (
            "settings_connectivity_denied",
            "The system denied permission to change this setting.",
        ),
        "timeout": (
            "settings_connectivity_timeout",
            "NetworkManager did not respond in time.",
        ),
        "failed": (
            "settings_connectivity_failed",
            "Could not read or change the system setting.",
        ),
        "not_applied": (
            "settings_connectivity_not_applied",
            "NetworkManager reports a different setting from the one requested.",
        ),
    }

    def receive_result():
        nonlocal receive_job, last_error, change_after_read
        try:
            state, error, requested = results.get_nowait()
        except Empty:
            receive_job = panel.after(75, receive_result)
            return
        receive_job = None
        if requested is not None:
            last_error = error
        if state is None:
            check.state(["disabled", "alternate"])
        else:
            if requested is None and state.available and enabled.get() != state.enabled:
                last_error = None
            enabled.set(state.enabled if state.available else False)
            check.state(["!alternate", "!disabled" if state.available else "disabled"])
        address.set(
            app.tr("settings_connectivity_uri", "Check address: {uri}").format(
                uri=state.uri
            )
            if state is not None and state.uri
            else ""
        )
        status_key = (
            "not_configured"
            if state is not None and not state.available
            else error or last_error
        )
        show_status(app.tr(*messages[status_key]) if status_key else "")
        if change_after_read is not None:
            pending = change_after_read
            change_after_read = None
            if state is None or (state.available and state.enabled != pending):
                begin(pending)

    def begin(requested=None):
        nonlocal receive_job
        if receive_job is not None:
            return
        if requested is not None:
            show_pending_change()

        def worker():
            state, error = None, None
            try:
                if requested is not None:
                    connectivity.set_enabled(requested)
            except connectivity.ConnectivityError as exc:
                error = str(exc)
            try:
                state = connectivity.read_status()
            except connectivity.ConnectivityError as exc:
                error = error or str(exc)
            if (
                error is None
                and requested is not None
                and state is not None
                and (not state.available or state.enabled != requested)
            ):
                error = "not_applied"
            results.put((state, error, requested))

        app.run_async(worker, job_name="NetworkManager connectivity")
        receive_job = panel.after(75, receive_result)

    def show_pending_change():
        check.state(["disabled"])
        show_status(
            app.tr("settings_connectivity_applying", "Updating the system setting…")
        )

    def show_status(text):
        status.set(text)
        if text:
            status_label.pack(anchor="w", pady=(4, 0))
        else:
            status_label.pack_forget()

    def change():
        nonlocal change_after_read
        requested = enabled.get()
        enabled.set(not requested)
        if receive_job is None:
            begin(requested)
        else:
            change_after_read = requested
            show_pending_change()

    def refresh():
        nonlocal refresh_job
        if panel.winfo_ismapped():
            begin()
            refresh_job = panel.after(5000, refresh)
        else:
            refresh_job = None

    def show(event):
        nonlocal last_error
        if event.widget is panel and refresh_job is None:
            if receive_job is None:
                last_error = None
            refresh()

    def hide(event):
        nonlocal refresh_job
        if event.widget is panel and refresh_job is not None:
            panel.after_cancel(refresh_job)
            refresh_job = None

    def destroy(event):
        hide(event)
        if event.widget is panel and receive_job is not None:
            panel.after_cancel(receive_job)

    def close_info(_event=None):
        nonlocal info_window
        info_window.destroy()
        info_window = None
        info_button.focus_set()
        return "break"

    def show_info(_event=None):
        nonlocal info_window
        if info_window is not None and info_window.winfo_exists():
            info_window.deiconify()
            info_window.lift()
            return "break"

        info_window = tk.Toplevel(panel)
        info_window.title(label)
        info_window.transient(panel.winfo_toplevel())
        info_window.resizable(False, False)
        info_window.protocol("WM_DELETE_WINDOW", close_info)
        info_window.bind("<Escape>", close_info)
        body = ttk.Frame(info_window, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=explanation, justify="left", wraplength=480).pack(
            anchor="w"
        )
        ttk.Label(body, textvariable=address, justify="left", wraplength=480).pack(
            anchor="w", pady=(8, 0)
        )
        close_button = ttk.Button(
            body, text=app.tr("btn_close", "Close"), command=close_info
        )
        close_button.pack(anchor="e", pady=(12, 0))
        close_button.bind("<Return>", close_info)
        close_button.focus_set()
        return "break"

    label = app.tr("settings_connectivity_label", "Allow the system internet check")
    row = ttk.Frame(panel)
    row.pack(anchor="w")
    check = ttk.Checkbutton(
        row,
        text=label,
        variable=enabled,
        command=change,
    )
    check.state(["disabled", "alternate"])
    check.pack(side="left")
    info_button = ttk.Button(row, text="ⓘ", width=3, command=show_info)
    info_button.pack(side="left", padx=(6, 0))
    info_button.bind("<Return>", show_info)
    explanation = app.tr(
        "settings_connectivity_description",
        "NetworkManager regularly contacts an internet server to check your "
        "connection. If the request bypasses the VPN, the server operator sees "
        "the IP address of your regular connection.\n\n"
        "When switched off, these system requests stop. Sign-in pages on hotel "
        "and guest Wi-Fi may stop opening automatically, and connection problems "
        "may be harder to detect.\n\n"
        "NetMon then checks the connection itself with a ping to Cloudflare or "
        "Google at most once per minute while the network is stable. It checks "
        "again when the network or VPN changes. With a VPN active, the ping normally "
        "goes through the tunnel. Without a VPN, the provider sees your IP address.\n\n"
        "The setting applies system-wide and stays in effect after removing NetMon. "
        "Other programs can still bypass the VPN. An active killswitch protects "
        "against that.",
    )
    status_label = ttk.Label(panel, textvariable=status, justify="left", wraplength=620)
    show_status(status.get())
    panel.bind("<Map>", show, add="+")
    panel.bind("<Unmap>", hide, add="+")
    panel.bind("<Destroy>", destroy, add="+")
