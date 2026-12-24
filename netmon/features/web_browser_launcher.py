"""Start the protected NetMon browser from the desktop application menu."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from queue import Empty, SimpleQueue
import sys
from threading import Thread
from tkinter import TclError, messagebox

from netmon.core.state import get_netmon_state_dir
from netmon.features import web_browser_updates
from netmon.modules.secure_browser.session import BrowserSandboxError, BrowserSession


def _startup_warning():
    version, fallback = web_browser_updates.installed_status()
    if version is None:
        return ""
    installed = web_browser_updates.version_label(version)
    warnings = []
    if fallback:
        warnings.append(
            f"Die aktive ESR-Auswahl ist ungültig. Firefox ESR {installed} "
            "wird als Ersatzversion verwendet."
        )
    try:
        latest = web_browser_updates.esr_version(
            web_browser_updates.latest_esr_release()
        )
    except (OSError, HTTPException, RecursionError, ValueError):
        latest = None
    if latest is not None and latest > version:
        warnings.append(
            f"Firefox ESR {web_browser_updates.version_label(latest)} ist verfügbar."
        )
    if warnings:
        warnings.append("Öffne NetMon und wähle dort „Firefox ESR aktualisieren“.")
    return "\n\n".join(warnings)


def _run_browser(browser):
    notices = SimpleQueue()
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="netmon-browser") as jobs:
        running = jobs.submit(browser.open, "https://netmonroots.com/", wait=True)
        try:
            if not running.done():
                Thread(
                    target=lambda: notices.put(_startup_warning()),
                    name="netmon-browser-release-check",
                    daemon=True,
                ).start()
            while not running.done():
                try:
                    warning = notices.get(timeout=0.15)
                except Empty:
                    continue
                if warning:
                    try:
                        messagebox.showwarning("NetMonRoots Browser", warning)
                    except TclError:
                        print(warning, file=sys.stderr)
            running.result()
        finally:
            browser.close()


def run_from_menu():
    try:
        browser = BrowserSession(Path(get_netmon_state_dir()) / "web-browser")
        _run_browser(browser)
    except (BrowserSandboxError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        try:
            messagebox.showerror("NetMonRoots Browser", str(exc))
        except TclError:
            pass
        return 1
    return 0
