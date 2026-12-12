"""Tk controls for Chad's API key and ChatGPT account connection."""

import queue
import threading
import tkinter as tk
from tkinter import ttk

from netmon.services.chad_account import ChatGPTAccount


class ChadConnectionControls:
    def __init__(self, app, frame, api_row, api_model_row):
        self.app = app
        self.frame = frame
        self.service = app.ai_online_service
        self.api_row = api_row
        self.api_model_row = api_model_row
        self.models = {}
        self._account_id = ""
        self._model_request = None
        self.provider = tk.StringVar(
            master=frame,
            value=(
                "chatgpt" if app.settings.get("chad_connection") == "chatgpt" else "api"
            ),
        )
        self.account_label = tk.StringVar(master=frame)
        self.account_model = tk.StringVar(master=frame)
        self.status = tk.StringVar(master=frame)
        self.account = ChatGPTAccount(frame, app.netmon_state_dir, self._refresh)
        self._build()
        frame.bind("<Destroy>", self._close, add="+")
        self._select_provider(persist=False)

    def _build(self):
        tr = self.app.tr
        selector = ttk.Frame(self.frame)
        selector.pack(fill="x", before=self.api_row, pady=(8, 0))
        ttk.Label(selector, text=tr("chad_connection_label", "Zugang")).pack(
            side="left"
        )
        self.provider_buttons = []
        for value, label in (
            ("api", tr("chad_connection_api", "OpenAI-API")),
            ("chatgpt", tr("chad_connection_account", "ChatGPT-Abo")),
        ):
            button = ttk.Radiobutton(
                selector,
                text=label,
                value=value,
                variable=self.provider,
                command=self._select_provider,
            )
            button.pack(side="left", padx=(8, 0))
            self.provider_buttons.append(button)

        self.account_frame = ttk.Frame(self.frame)
        account_row = ttk.Frame(self.account_frame)
        account_row.pack(fill="x")
        self.accounts = ttk.Combobox(
            account_row, textvariable=self.account_label, state="disabled", width=32
        )
        self.accounts.pack(side="left", padx=(0, 6))
        self.accounts.bind("<<ComboboxSelected>>", self._select_account)
        self.sign_in = ttk.Button(account_row, command=self._sign_in)
        self.sign_in.pack(side="left", padx=(0, 6))
        self.add_account = ttk.Button(
            account_row,
            text=tr("chad_account_add", "Konto hinzufügen"),
            command=self._add_account,
        )
        self.add_account.pack(side="left", padx=(0, 6))
        self.sign_out = ttk.Button(
            account_row,
            text=tr("chad_account_sign_out", "Abmelden"),
            command=self._sign_out,
        )
        self.sign_out.pack(side="left", padx=(0, 6))
        self.usage = ttk.Button(
            account_row,
            text=tr("chad_account_usage", "Abo-Nutzung"),
            command=self.account.open_usage,
        )
        self.usage.pack(side="left")

        model_row = ttk.Frame(self.account_frame)
        model_row.pack(fill="x", pady=(6, 0))
        ttk.Label(model_row, text=tr("chad_settings_label_model", "Modell:")).pack(
            side="left"
        )
        self.account_models = ttk.Combobox(
            model_row, textvariable=self.account_model, state="disabled", width=32
        )
        self.account_models.pack(side="left", padx=(6, 0))
        self.account_models.bind("<<ComboboxSelected>>", self._select_model)
        ttk.Label(self.account_frame, textvariable=self.status, wraplength=680).pack(
            anchor="w", pady=(6, 0)
        )

    def _select_provider(self, *, persist=True):
        provider = self.provider.get()
        if persist and self._systemcheck_busy():
            self.provider.set(self.service.connection)
            return
        if provider == "chatgpt":
            self.api_row.pack_forget()
            self.api_model_row.pack_forget()
            self.account_frame.pack(
                fill="x", after=self.provider_buttons[0].master, pady=(6, 0)
            )
        else:
            self.account_frame.pack_forget()
            selector = self.provider_buttons[0].master
            self.api_row.pack(fill="x", after=selector, pady=(6, 0))
            self.api_model_row.pack(fill="x", after=self.api_row, pady=(8, 0))

        # Clear the account snapshot before switching to a newly selected route.
        self.service.set_account()
        self.service.connection = provider
        if persist:
            self.app.settings["chad_connection"] = provider
            self.app.save_settings(log_success=False)
        self.sync_enabled()

    def sync_enabled(self):
        enabled = self.app.chad_enabled_var.get()
        for button in self.provider_buttons:
            button.configure(state="normal" if enabled else "disabled")
        self.account.set_enabled(enabled and self.provider.get() == "chatgpt")
        self._refresh()

    def _sign_in(self):
        if self.account.signing_in:
            self.account.cancel()
        elif not self._systemcheck_busy():
            self.account.sign_in()

    def _add_account(self):
        if not self._systemcheck_busy():
            self.account.sign_in(add=True)

    def _sign_out(self):
        if not self._systemcheck_busy():
            self.account.sign_out()

    def _select_account(self, _event):
        if self._systemcheck_busy():
            self.account_label.set(self.account.accounts.get(self.account.selected, ""))
            return
        index = self.accounts.current()
        if index >= 0:
            self.account.select(list(self.account.accounts)[index])

    def _select_model(self, _event):
        index = self.account_models.current()
        if index >= 0:
            self.select_model(list(self.models)[index])

    def select_model(self, model):
        if model in self.models and not self._systemcheck_busy():
            self.app.settings["chad_account_model"] = model
            self.app.save_settings(log_success=False)
        self._refresh()

    def select_reasoning(self, effort):
        if not self._systemcheck_busy():
            self.app.settings["chad_account_reasoning"] = effort
            self.app.save_settings(log_success=False)
        self._refresh()

    def _systemcheck_busy(self):
        if not getattr(self.app, "security_systemcheck_running", False):
            return False
        self.app.chad_analysis_status_var.set(
            self.app.tr(
                "chad_connection_systemcheck_running",
                "Zugang kann nach Abschluss des Systemchecks gewechselt werden.",
            )
        )
        return True

    def _refresh(self):
        enabled = (
            self.service.connection == "chatgpt" and self.app.chad_enabled_var.get()
        )
        if (
            not enabled
            or self._account_id != self.account.selected
            or (not self.account.signed_in and not self.account.busy)
        ):
            self.models = {}
            self._account_id = self.account.selected
            self._model_request = None
        token = self.account.access
        if enabled and token and not self.models and not self.account.busy:
            self._load_models(token)

        tr = self.app.tr
        ready = enabled and not self.account.busy
        self.accounts.configure(
            values=list(self.account.accounts.values()),
            state="readonly" if ready and self.account.accounts else "disabled",
        )
        self.account_label.set(self.account.accounts.get(self.account.selected, ""))
        self.sign_in.configure(
            text=(
                tr("chad_account_cancel", "Anmeldung abbrechen")
                if self.account.signing_in
                else tr("chad_account_sign_in", "Mit ChatGPT fortfahren")
            ),
            state="normal" if ready or self.account.signing_in else "disabled",
        )
        self.add_account.configure(
            state="normal" if ready and self.account.accounts else "disabled"
        )
        self.sign_out.configure(
            state="normal" if ready and self.account.signed_in else "disabled"
        )
        self.usage.configure(state="normal" if enabled else "disabled")
        self.account_models.configure(
            values=list(self.models.values()),
            state="readonly" if ready and token and self.models else "disabled",
        )
        preferred = self.app.settings.get("chad_account_model")
        model = preferred if preferred in self.models else next(iter(self.models), "")
        if model:
            self.account_models.current(list(self.models).index(model))
        else:
            self.account_model.set("")
        self.service.set_account(
            token,
            model,
            self.account.expires,
            self.app.settings.get("chad_account_reasoning"),
        )
        self.status.set(self._status(token))
        self.app.refresh_chad_runtime_status()

    def _status(self, token):
        if token and self.models:
            return self.app.tr("chad_account_ready", "ChatGPT-Abo verbunden.")
        if token and self._model_request:
            _, _, result = self._model_request
            return result or self.app.tr(
                "chad_account_loading_models", "Verfügbare Modelle werden geladen …"
            )
        return self.account.message or self.app.tr(
            "chad_account_disconnected", "Kein ChatGPT-Abo verbunden."
        )

    def _load_models(self, token):
        if self._model_request and self._model_request[0] == token:
            return
        results = queue.Queue(maxsize=1)
        request = (token, results, "")
        self._model_request = request

        def worker():
            try:
                results.put(self.service.account_models(token))
            except Exception:
                results.put({})

        def poll():
            if self._model_request is not request:
                return
            try:
                models = results.get_nowait()
            except queue.Empty:
                self.frame.after(45, poll)
                return
            self._model_request = (
                token,
                results,
                self.app.tr(
                    "chad_account_models_unavailable",
                    "Keine verwendbaren Modelle gefunden. Bitte erneut verbinden.",
                ),
            )
            if self.account.access == token:
                self.models = models
                if models:
                    self._model_request = None
            self._refresh()

        threading.Thread(target=worker, daemon=True).start()
        self.frame.after(45, poll)

    def _close(self, event):
        if event.widget is self.frame:
            self._model_request = None
            self.account.close()
            self.service.set_account()
