"""Manage the NetMon ChatGPT helper from a desktop event loop."""

import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import urlsplit

_HELPER = Path(__file__).with_name("chad_account_helper.py")
_MAX_REPLY = 256 * 1024
USAGE_URL = "https://chatgpt.com/settings/usage"


def _desktop_environment():
    return {
        name: value
        for name, value in os.environ.items()
        if name not in {"OPENAI_API_KEY", "OPENAI_ACCESS_TOKEN", "OPENAI_REFRESH_TOKEN"}
    }


def _open_system_browser(url):
    # NetMon's generic URL action logs its URL. OAuth URLs carry per-login state.
    try:
        subprocess.Popen(
            ["/usr/bin/xdg-open", url],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=_desktop_environment(),
        )
    except OSError:
        return False
    return True


class ChatGPTAccount:
    def __init__(self, scheduler, state_dir, changed):
        self._scheduler = scheduler
        self._lock_path = Path(state_dir) / "chad-chatgpt-account.lock"
        self._changed = changed
        self.accounts = {}
        self.selected = ""
        self.signed_in = False
        self.message = ""
        self.expires = 0
        self._token = ""
        self._process = None
        self._mode = ""
        self._deadline = 0
        self._refresh_job = None
        self._enabled = False
        self._cancelled = False
        self._reload = False
        self._buffer = b""
        self._received = 0
        self._result = {}

    @property
    def access(self):
        return self._token if self._enabled and self.expires > time.time() else ""

    @property
    def busy(self):
        return self._process is not None

    @property
    def signing_in(self):
        return self._mode == "signin" and not self._cancelled

    def set_enabled(self, enabled):
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if enabled:
            if self.busy:
                self._reload = True
            else:
                self._start("load")
        else:
            self._clear_access()
            self._cancel_refresh()
            self.cancel()

    def sign_in(self, *, add=False):
        self._start("signin", "" if add else self.selected)

    def select(self, client_id):
        if client_id != self.selected and client_id in self.accounts:
            self._start("select", client_id)

    def sign_out(self):
        if self.signed_in:
            self._start("signout", self.selected)

    def cancel(self):
        if self.busy and not self._cancelled:
            self._cancelled = True
            self._process.stdin.close()
            self._deadline = time.monotonic() + 42
            self.message = "Anmeldung abgebrochen."
            self._changed()

    def close(self):
        self._enabled = False
        self._clear_access()
        self._cancel_refresh()
        if self.busy:
            process, self._process = self._process, None
            process.stdin.close()
            process.stdout.close()

            def reap():
                try:
                    process.wait(timeout=42)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

            threading.Thread(target=reap, daemon=True).start()

    @staticmethod
    def open_usage():
        return _open_system_browser(USAGE_URL)

    def _cancel_refresh(self):
        if self._refresh_job is not None:
            self._scheduler.after_cancel(self._refresh_job)
            self._refresh_job = None

    def _clear_access(self):
        self._token = ""
        self.expires = 0

    def _start(self, mode, selected=None):
        if not self._enabled or self.busy:
            return
        self._cancel_refresh()
        self._clear_access()
        args = ["/usr/bin/python3", "-IB", str(_HELPER), mode, str(self._lock_path)]
        if selected is not None:
            args.append(selected)
        try:
            self._process = subprocess.Popen(
                args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=_desktop_environment(),
            )
        except OSError:
            self.message = "ChatGPT-Anmeldung konnte nicht gestartet werden."
            self._changed()
            return
        os.set_blocking(self._process.stdout.fileno(), False)
        self._mode = mode
        self._cancelled = False
        self._buffer = b""
        self._received = 0
        self._result = {}
        self._deadline = time.monotonic() + (215 if mode == "signin" else 42)
        self.message = "ChatGPT-Verbindung wird vorbereitet …"
        self._changed()
        self._scheduler.after(40, self._poll)

    def _poll(self):
        process = self._process
        if process is None:
            return
        finished = process.poll() is not None
        if not self._cancelled:
            try:
                self._read(process.stdout.fileno())
            except (OSError, ValueError, RecursionError):
                self.cancel()
                self.message = "ChatGPT-Anmeldung konnte nicht verarbeitet werden."
                self._changed()
        if finished:
            if not self._cancelled and self._buffer:
                self._result = {}
            self._finish()
            return
        if time.monotonic() >= self._deadline:
            if not self._cancelled:
                self.cancel()
                self.message = "Zeitlimit für die ChatGPT-Anmeldung erreicht."
                self._changed()
            else:
                process.kill()
        self._scheduler.after(40, self._poll)

    def _read(self, fd):
        while True:
            try:
                chunk = os.read(fd, 16 * 1024)
            except BlockingIOError:
                return
            if not chunk:
                return
            self._received += len(chunk)
            if self._received > _MAX_REPLY:
                raise ValueError("Oversized account reply")
            *lines, self._buffer = (self._buffer + chunk).split(b"\n")
            for line in lines:
                data = json.loads(line)
                if "browser" in data:
                    url = urlsplit(data["browser"])
                    if (
                        not self.signing_in
                        or url.scheme != "https"
                        or url.netloc != "auth.openai.com"
                        or url.path != "/api/accounts/authorize"
                        or url.fragment
                        or not _open_system_browser(data["browser"])
                    ):
                        raise ValueError("OAuth URL rejected")
                    self.message = "Bitte die Anmeldung im Browser abschließen."
                    self._changed()
                else:
                    self._result = data

    def _finish(self):
        process, self._process = self._process, None
        process.stdin.close()
        process.stdout.close()
        self._buffer = b""
        self._mode = ""
        result, self._result = self._result, {}

        if self._enabled and not self._cancelled:
            if "accounts" in result:
                self.accounts = {
                    item["client_id"]: f'{item["label"]} ({item["number"]})'
                    for item in result["accounts"]
                }
                self.selected = result["selected"]
                self.signed_in = result["signed_in"]
                token = result["access"]
                if result["plan"] and re.fullmatch(
                    r"[A-Za-z0-9._~+/=-]{1,16384}", token
                ):
                    self._token = token
                    self.expires = result["expires"]
                self.message = result["message"]
            else:
                self.message = (
                    result.get("error") or "ChatGPT-Verbindung nicht verfügbar."
                )

        self._changed()
        if self._enabled and self._reload:
            self._reload = False
            self._start("load")
        elif self._enabled and self.signed_in:
            delay = max(1, min(self.expires - time.time() - 40, 86400))
            self._refresh_job = self._scheduler.after(
                int((delay if self.access else 60) * 1000), self._refresh
            )

    def _refresh(self):
        self._refresh_job = None
        self._start("load", self.selected)
