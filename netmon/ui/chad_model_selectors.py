"""Model and reasoning controls in the Chad composer."""

from tkinter import ttk

from netmon.core.chad_models import api_model_choices, reasoning_options

_EFFORT_LABELS = {
    "": ("chad_reasoning_default", "Standard"),
    "none": ("chad_reasoning_none", "Aus"),
    "low": ("chad_reasoning_low", "Niedrig"),
    "medium": ("chad_reasoning_medium", "Mittel"),
    "high": ("chad_reasoning_high", "Hoch"),
    "xhigh": ("chad_reasoning_xhigh", "Sehr hoch"),
    "max": ("chad_reasoning_max", "Maximal"),
}


class ChadModelSelectors:
    def __init__(self, app, frame):
        self.app = app
        self.models = {}
        self.levels = ("",)
        ttk.Label(
            frame, text=app.tr("chad_settings_label_model", "Modell:").rstrip(":")
        ).grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.model = ttk.Combobox(frame, width=29, state="disabled")
        self.model.grid(row=0, column=1, sticky="w", padx=(0, 12))
        ttk.Label(frame, text=app.tr("chad_reasoning_label", "Reasoning")).grid(
            row=0, column=2, sticky="w", padx=(0, 6)
        )
        self.reasoning = ttk.Combobox(frame, width=14, state="disabled")
        self.reasoning.grid(row=0, column=3, sticky="w")
        self.model.bind("<<ComboboxSelected>>", self._select_model)
        self.reasoning.bind("<<ComboboxSelected>>", self._select_reasoning)
        self.refresh()

    def refresh(self):
        app = self.app
        service = vars(app).get("ai_online_service")
        connection = vars(app).get("chad_connection_controls")
        settings = vars(app).get("settings", {})
        account = service is not None and service.connection == "chatgpt"
        enabled = (
            service is not None
            and app.chad_enabled_var.get()
            and not vars(app).get("security_systemcheck_running", False)
        )
        if account and connection is not None:
            self.models = connection.models
            model = service.active_model()
            enabled = enabled and service.is_available()
        elif account:
            self.models = {}
            model = ""
        else:
            model_var = vars(app).get("chad_model_var")
            model = model_var.get() if model_var is not None else ""
            api_models = vars(app).get("chad_model_choices", ())
            self.models = api_model_choices(
                (*api_models, model) if model else api_models
            )
        self.model.configure(
            values=list(self.models.values()),
            state="readonly" if enabled and self.models else "disabled",
        )
        if model in self.models:
            self.model.current(list(self.models).index(model))
        else:
            self.model.set(app.tr("chad_connection_no_models", "Kein Modell verfügbar"))
        self.levels = reasoning_options(model)
        effort = settings.get(
            "chad_account_reasoning" if account else "chad_api_reasoning"
        )
        self.reasoning.configure(
            values=[app.tr(*_EFFORT_LABELS[level]) for level in self.levels],
            state="readonly" if enabled and len(self.levels) > 1 else "disabled",
        )
        self.reasoning.current(
            self.levels.index(effort) if effort in self.levels else 0
        )

    def _select_model(self, _event):
        app = self.app
        index = self.model.current()
        if index < 0 or vars(app).get("security_systemcheck_running", False):
            self.refresh()
            return
        model = list(self.models)[index]
        if app.ai_online_service.connection == "chatgpt":
            app.chad_connection_controls.select_model(model)
        else:
            app.chad_model_var.set(model)
            app.settings["chad_model"] = model
            app.apply_chad_model_selection()
            app.save_settings(log_success=False)

    def _select_reasoning(self, _event):
        app = self.app
        index = self.reasoning.current()
        if index < 0 or vars(app).get("security_systemcheck_running", False):
            self.refresh()
            return
        if app.ai_online_service.connection == "chatgpt":
            app.chad_connection_controls.select_reasoning(self.levels[index])
        else:
            app.settings["chad_api_reasoning"] = self.levels[index]
            app.apply_chad_model_selection()
            app.save_settings(log_success=False)
