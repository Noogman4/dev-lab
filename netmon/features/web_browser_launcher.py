"""Start the protected NetMon browser from the desktop application menu."""

from pathlib import Path
import sys
from tkinter import TclError, messagebox

from netmon.core.state import get_netmon_state_dir
from netmon.modules.secure_browser.session import BrowserSandboxError, BrowserSession


def run_from_menu():
    try:
        browser = BrowserSession(Path(get_netmon_state_dir()) / "web-browser")
        browser.open("https://netmonroots.com/", wait=True)
    except (BrowserSandboxError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        try:
            messagebox.showerror("NetMonRoots Browser", str(exc))
        except TclError:
            pass
        return 1
    return 0
