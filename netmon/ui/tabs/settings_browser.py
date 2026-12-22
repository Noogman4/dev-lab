"""Settings page for the internal NetMonRoots Browser."""

from http.client import HTTPException
from queue import Empty, SimpleQueue
import subprocess
from threading import Event, Thread
import tkinter as tk
from tkinter import messagebox, ttk

from ...core import standalone_menu
from ...features import web_browser_downloads, web_browser_updates
from ...modules.secure_browser.session import (
    BLOCK_NOTIFICATIONS_SETTING,
    CLEAR_HISTORY_SETTING,
    PASSWORD_SETTING,
)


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

    app.var_netmon_browser_passwords = _build_policy_checkbox(
        app,
        group,
        2,
        PASSWORD_SETTING,
        app.tr(
            "settings_browser_passwords", "Passwörter im Browser speichern erlauben"
        ),
        app.tr(
            "settings_browser_passwords_hint",
            "Wirkt ab dem nächsten Browserstart. Gespeicherte Einträge bleiben erhalten.",
        ),
    )
    _build_download_bookmark(app, group)
    app.var_netmon_browser_block_notifications = _build_policy_checkbox(
        app,
        group,
        4,
        BLOCK_NOTIFICATIONS_SETTING,
        app.tr(
            "settings_browser_block_notifications",
            "Benachrichtigungsanfragen blockieren",
        ),
        app.tr(
            "settings_browser_block_notifications_hint",
            "Wirkt ab dem nächsten Browserstart und blockiert neue Anfragen von Webseiten.",
        ),
        default=True,
    )
    app.var_netmon_browser_clear_history = _build_policy_checkbox(
        app,
        group,
        5,
        CLEAR_HISTORY_SETTING,
        app.tr("settings_browser_clear_history", "Verlauf beim Beenden löschen"),
        app.tr(
            "settings_browser_clear_history_hint",
            "Wirkt ab dem nächsten Browserstart. Beim Beenden werden der Surf- und "
            "Downloadverlauf gelöscht. Cookies und heruntergeladene Dateien bleiben erhalten.",
        ),
    )
    _build_update_controls(app, group)


def _build_policy_checkbox(app, group, row, setting, label, hint, *, default=False):
    def saved_value():
        value = app.settings.get(setting)
        return value if isinstance(value, bool) else default

    variable = tk.BooleanVar(master=group, value=saved_value())

    def toggle():
        previous = saved_value()
        app.settings[setting] = variable.get()
        if not app.save_settings(log_success=False):
            app.settings[setting] = previous
            variable.set(previous)
            messagebox.showerror(
                label,
                app.tr(
                    "settings_browser_passwords_error",
                    "Die Einstellung konnte nicht gespeichert werden.",
                ),
                parent=group,
            )

    check = ttk.Checkbutton(group, text=label, variable=variable, command=toggle)
    check.grid(row=row, column=0, columnspan=2, sticky="w", pady=(4, 0))
    app.add_tooltip(check, hint)
    return variable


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

    version, fallback = web_browser_updates.installed_status()
    description = describe_version(version)
    if fallback:
        description += "\n" + app.tr(
            "settings_browser_runtime_fallback",
            "Aktive ESR-Auswahl ungültig. Ersatzversion in Betrieb. Bitte aktualisieren.",
        )
    version_text = tk.StringVar(master=group, value=description)
    status_text = tk.StringVar(master=group)
    results = SimpleQueue()
    cancelled = Event()
    update_count = 0
    warned_release = None
    progress_messages = {
        "installing": app.tr(
            "settings_browser_update_installing",
            "Mozilla-Paket wird geprüft und installiert. Das System kann Administratorrechte anfordern.",
        ),
    }

    def run_update():
        try:
            result = web_browser_updates.update_browser(
                lambda step: results.put(("progress", step)), cancelled
            )
        except web_browser_updates.UpdateCancelled:
            results.put(("cancelled", None))
        except (
            OSError,
            RuntimeError,
            ValueError,
            HTTPException,
            subprocess.SubprocessError,
        ) as exc:
            results.put(("error", str(exc)))
        else:
            results.put(("done", result))

    def receive_result():
        try:
            event, value = results.get_nowait()
        except Empty:
            group.after(100, receive_result)
            return
        if event == "progress":
            status_text.set(progress_messages[value])
            group.after(100, receive_result)
            return
        button.state(["!disabled"])
        if event == "error":
            status_text.set(
                app.tr(
                    "settings_browser_update_error",
                    "Firefox-ESR-Update fehlgeschlagen. {detail}",
                ).format(detail=value)
            )
        elif event == "cancelled":
            status_text.set(
                app.tr(
                    "settings_browser_update_cancelled",
                    "Firefox-ESR-Update abgebrochen.",
                )
            )
        else:
            version_text.set(describe_version(value.installed))
            status_text.set(_update_message(app, value))

    def check_now():
        nonlocal update_count
        update_count += 1
        button.state(["disabled"])
        status_text.set(
            app.tr(
                "settings_browser_update_running",
                "Verfügbare Firefox-ESR-Version bei Mozilla wird geprüft …",
            )
        )
        status.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        Thread(target=run_update, name="netmon-firefox-update", daemon=True).start()
        group.after(100, receive_result)

    ttk.Label(group, textvariable=version_text).grid(
        row=6, column=0, sticky="w", pady=(12, 0)
    )
    button = ttk.Button(
        group,
        text=app.tr("settings_browser_update_check", "Firefox ESR aktualisieren"),
        command=check_now,
    )
    app.btn_browser_update = button
    button.grid(row=6, column=1, sticky="e", padx=(8, 0), pady=(12, 0))
    status = ttk.Label(group, textvariable=status_text)
    status.bind(
        "<Configure>", lambda event: status.configure(wraplength=event.width), add="+"
    )

    def check_release():
        nonlocal next_release_check
        next_release_check = group.after(24 * 60 * 60 * 1000, check_release)
        if not app.var_netmon_browser.get() or button.instate(["disabled"]):
            return
        checks = SimpleQueue()
        started_before_update = update_count

        def fetch():
            try:
                checks.put(web_browser_updates.available_release_status())
            except (OSError, HTTPException, ValueError):
                checks.put(None)

        def show_result():
            nonlocal warned_release
            if update_count != started_before_update:
                return
            try:
                release = checks.get_nowait()
            except Empty:
                group.after(150, show_result)
                return
            message = _release_check_message(app, release)
            if message:
                status_text.set(message)
                status.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(4, 0))
            if (
                release is not None
                and release.installed is not None
                and release.installed < release.latest
                and warned_release != release.latest
            ):
                warned_release = release.latest
                messagebox.showwarning(
                    app.tr(
                        "settings_browser_update_check", "Firefox ESR aktualisieren"
                    ),
                    message,
                    parent=group.winfo_toplevel(),
                )

        Thread(target=fetch, name="netmon-firefox-release-check", daemon=True).start()
        group.after(150, show_result)

    def browser_toggled(*_args):
        nonlocal next_release_check
        if app.var_netmon_browser.get():
            group.after_cancel(next_release_check)
            next_release_check = group.after(3000, check_release)

    def stop_checks(_event):
        cancelled.set()
        group.after_cancel(next_release_check)
        app.var_netmon_browser.trace_remove("write", trace)

    next_release_check = group.after(3000, check_release)
    trace = app.var_netmon_browser.trace_add("write", browser_toggled)
    group.bind("<Destroy>", stop_checks, add="+")


def _release_check_message(app, result):
    if result is None:
        return app.tr(
            "settings_browser_release_check_failed",
            "Die Aktualität von Firefox ESR konnte nicht geprüft werden.",
        )
    if result.installed is None:
        return app.tr(
            "settings_browser_release_check_unusable",
            "Die Firefox-Basis ist nicht verfügbar. Prüfe sie über „Firefox ESR aktualisieren“.",
        )
    if result.installed < result.latest:
        return app.tr(
            "settings_browser_release_check_stale",
            "Firefox ESR {version} ist verfügbar. Aktualisiere den Browser hier.",
        ).format(version=web_browser_updates.version_label(result.latest))
    return ""


def _update_message(app, result):
    if result.updated:
        return app.tr(
            "settings_browser_update_done",
            "Firefox ESR {version} wurde installiert und wird beim nächsten Browserstart verwendet.",
        ).format(version=web_browser_updates.version_label(result.latest))
    return app.tr(
        "settings_browser_update_current",
        "NetMon verwendet bereits eine aktuelle Firefox-ESR-Version.",
    )


def _build_download_bookmark(app, group):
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
        row=3, column=0, columnspan=2, sticky="w", pady=(4, 0)
    )
