"""Settings page for the internal NetMonRoots Browser."""

from http.client import HTTPException
from queue import Empty, SimpleQueue
from threading import Thread
import tkinter as tk
from tkinter import messagebox, ttk

from ...core import standalone_menu
from ...features import web_browser_downloads, web_browser_updates
from ...modules.secure_browser.session import PASSWORD_SETTING


def build_settings_browser(app, browser_tab):
    group = ttk.LabelFrame(browser_tab, text="NetMonRoots Browser", padding=10)
    group.pack(fill="x", pady=(0, 10))
    group.columnconfigure(0, weight=1)
    ttk.Checkbutton(
        group,
        text=app.tr("settings_netmon_browser", "Eigenen Browser aktivieren"),
        variable=app.var_netmon_browser,
        command=app.on_netmon_browser_toggle,
    ).grid(row=0, column=0, columnspan=2, sticky="w")
    _build_menu_control(app, group)

    password_var = app.var_netmon_browser_passwords = tk.BooleanVar(
        master=group, value=app.settings.get(PASSWORD_SETTING) is True
    )
    password_label = app.tr(
        "settings_browser_passwords", "Passwörter im Browser speichern erlauben"
    )

    def toggle_passwords():
        previous = app.settings.get(PASSWORD_SETTING) is True
        app.settings[PASSWORD_SETTING] = password_var.get()
        if not app.save_settings(log_success=False):
            app.settings[PASSWORD_SETTING] = previous
            password_var.set(previous)
            messagebox.showerror(
                password_label,
                app.tr(
                    "settings_browser_passwords_error",
                    "Die Einstellung konnte nicht gespeichert werden.",
                ),
                parent=group,
            )

    password_check = ttk.Checkbutton(
        group, text=password_label, variable=password_var, command=toggle_passwords
    )
    password_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))
    app.add_tooltip(
        password_check,
        app.tr(
            "settings_browser_passwords_hint",
            "Wirkt ab dem nächsten Browserstart. Gespeicherte Einträge bleiben erhalten.",
        ),
    )
    _build_update_controls(app, group)
    _build_download_controls(app, group)


def _build_menu_control(app, group):
    entry = standalone_menu.NETMON_BROWSER
    label = app.tr("settings_netmon_browser_menu", "Eigenen Browser im Menü anzeigen")
    try:
        visible = standalone_menu.menu_visible(entry)
    except (OSError, UnicodeError):
        visible = False
    variable = tk.BooleanVar(master=group, value=visible)

    def toggle():
        show = variable.get()
        try:
            standalone_menu.set_menu_visible(
                entry, show, standalone_menu.netmon_browser_command() if show else ()
            )
        except (OSError, ValueError) as exc:
            variable.set(not show)
            messagebox.showerror(
                label,
                app.tr(
                    "settings_standalone_menu_error",
                    "The app menu entry could not be changed.",
                )
                + "\n\n"
                + str(exc),
                parent=group,
            )

    ttk.Checkbutton(group, text=label, variable=variable, command=toggle).grid(
        row=1, column=0, columnspan=2, sticky="w", pady=(4, 0)
    )


def _build_update_controls(app, group):
    def describe_version(version):
        if version is None:
            return app.tr(
                "settings_browser_version_missing", "Firefox ESR nicht verfügbar"
            )
        return "Firefox ESR " + web_browser_updates.version_label(version)

    version_text = tk.StringVar(
        master=group, value=describe_version(web_browser_updates.installed_version())
    )
    status_text = tk.StringVar(master=group)
    results = SimpleQueue()

    def run_check():
        try:
            results.put(web_browser_updates.check_for_update())
        except (OSError, HTTPException, ValueError, RecursionError):
            results.put(None)

    def receive_result():
        try:
            result = results.get_nowait()
        except Empty:
            group.after(100, receive_result)
            return
        button.state(["!disabled"])
        if result is None:
            status_text.set(
                app.tr(
                    "settings_browser_update_error",
                    "Firefox-Update konnte nicht geprüft werden.",
                )
            )
        else:
            version_text.set(describe_version(result.installed))
            status_text.set(_update_message(app, result))

    def check_now():
        button.state(["disabled"])
        status_text.set(
            app.tr("settings_browser_update_running", "Firefox-Update wird geprüft …")
        )
        Thread(
            target=run_check, name="netmon-firefox-update-check", daemon=True
        ).start()
        group.after(100, receive_result)

    ttk.Label(group, textvariable=version_text).grid(
        row=3, column=0, sticky="w", pady=(12, 0)
    )
    button = ttk.Button(
        group,
        text=app.tr("settings_browser_update_check", "Auf Firefox-Update prüfen"),
        command=check_now,
    )
    button.grid(row=3, column=1, sticky="e", padx=(8, 0), pady=(12, 0))
    status = ttk.Label(group, textvariable=status_text)
    status.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 0))
    status.bind(
        "<Configure>", lambda event: status.configure(wraplength=event.width), add="+"
    )


def _update_message(app, result):
    if result.installed is not None and result.installed >= result.latest:
        return app.tr(
            "settings_browser_update_current",
            "Kein neueres Firefox ESR bei Mozilla verfügbar.",
        )
    version = web_browser_updates.version_label(result.latest)
    message = app.tr(
        "settings_browser_update_latest", "Mozilla bietet Firefox ESR {version} an."
    ).format(version=version)
    if result.package_available is None:
        availability = app.tr(
            "settings_browser_update_apt_error",
            "APT-Paketlisten konnten nicht gelesen werden.",
        )
    elif result.package_available:
        availability = app.tr(
            "settings_browser_update_package_available",
            "Ein passendes NetMon-Paket steht in den lokalen APT-Paketlisten.",
        )
    else:
        availability = app.tr(
            "settings_browser_update_package_missing",
            "In den lokalen APT-Paketlisten steht noch kein passendes NetMon-Paket.",
        )
    return f"{message} {availability}"


def _build_download_controls(app, group):
    label = app.tr(
        "settings_netmon_browser_download_bookmark",
        "Browser-Downloads als Lesezeichen im Dateimanager anzeigen",
    )
    try:
        bookmarked = web_browser_downloads.bookmark_enabled()
    except (OSError, ValueError):
        bookmarked = False
    variable = tk.BooleanVar(master=group, value=bookmarked)

    def toggle():
        enabled = variable.get()
        try:
            web_browser_downloads.set_bookmark_enabled(enabled)
        except (OSError, ValueError) as exc:
            variable.set(not enabled)
            messagebox.showerror(
                label,
                app.tr(
                    "settings_netmon_browser_download_bookmark_error",
                    "Das Lesezeichen konnte nicht aktualisiert werden.",
                )
                + "\n\n"
                + str(exc),
                parent=group,
            )

    ttk.Checkbutton(group, text=label, variable=variable, command=toggle).grid(
        row=5, column=0, columnspan=2, sticky="w", pady=(12, 0)
    )
    ttk.Button(
        group,
        text=app.tr(
            "settings_netmon_browser_open_downloads", "Browser-Downloadordner öffnen"
        ),
        command=app.open_browser_downloads,
    ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
