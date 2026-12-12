"""Launch the standalone desktop apps from their NetMon tabs."""

import os
from pathlib import Path
import subprocess
from tkinter import messagebox, ttk

from ...core.standalone_menu import SECURE_BROWSER

SECURE_BROWSER_DEV_EXECUTABLE = (
    Path(__file__).resolve().parents[3] / "secure-browser/.venv/bin/secure-browser"
)


def secure_browser_command():
    launchers = (Path("/usr/bin/secure-browser"), SECURE_BROWSER_DEV_EXECUTABLE)
    executable = next(
        (path for path in launchers if path.is_file() and os.access(path, os.X_OK)),
        None,
    )
    return (str(executable), "-qwindowicon", SECURE_BROWSER.icon) if executable else ()


def linux_reader_command():
    path = Path("/usr/bin/netmon-linux-reader")
    return (str(path),) if path.is_file() and os.access(path, os.X_OK) else ()


def build_secure_browser_launcher_tab(app):
    app.tab_secure_browser = _build_launcher_tab(
        app,
        app.nb,
        app.tr("tab_secure_browser", "🌐 Secure Browser"),
        app.tr("standalone_secure_browser_start", "Start Secure Browser"),
        secure_browser_command,
    )


def build_linux_reader_launcher_tab(app):
    app.tab_linux_help = _build_launcher_tab(
        app,
        app.tools_nb,
        app.tr("tools_tab_linux", "Linux"),
        app.tr("standalone_linux_reader_start", "Start Linux Reader"),
        linux_reader_command,
    )


def _build_launcher_tab(app, notebook, tab_text, action, resolve_command):
    tab = ttk.Frame(notebook, padding=10)
    notebook.add(tab, text=tab_text)
    tab.columnconfigure(0, weight=1)

    panel = ttk.Frame(tab, width=440, height=76)
    panel.grid(row=0, column=0, pady=16)
    panel.grid_propagate(False)
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(0, weight=1)

    def check_exit(process):
        exit_code = process.poll()
        if exit_code is None:
            panel.after(500, check_exit, process)
            return
        button.state(["!disabled"])
        if exit_code != 0:
            messagebox.showerror(
                action,
                app.tr(
                    "standalone_module_exit",
                    "The standalone app closed with exit code {code}.",
                ).format(code=exit_code),
                parent=tab,
            )

    def launch():
        command = resolve_command()
        if not command:
            messagebox.showinfo(
                action,
                app.tr(
                    "standalone_module_missing",
                    "Install the standalone app before starting it here.",
                ),
                parent=tab,
            )
            return

        env = os.environ.copy()
        for name in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
            env.pop(name, None)
        try:
            process = subprocess.Popen(
                command,
                cwd="/",
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as exc:
            messagebox.showerror(
                action,
                app.tr(
                    "standalone_module_start_failed",
                    "The standalone app could not be started.",
                )
                + "\n"
                + str(exc),
                parent=tab,
            )
            return

        button.state(["disabled"])
        panel.after(500, check_exit, process)

    button = ttk.Button(panel, text=action, command=launch)
    button.grid(row=0, column=0, sticky="ew", padx=24)
    return tab
