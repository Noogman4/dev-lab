import json
import os
import time
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace

import pytest

from netmon.services import chad_account, chad_account_helper
from netmon.services.ai_online_service import AiOnlineService, OPENAI_MODELS_URL
from netmon.ui import chad_connection
from netmon.ui.chad_model_selectors import ChadModelSelectors
from netmon.ui.tabs.chad_settings_tab import build_chad_settings_connection


def test_chatgpt_responses_use_account_model_and_keep_api_key(monkeypatch):
    service = AiOnlineService()
    service.api_key = "fixture-api-key"
    service.set_account("fixture-oauth", "account-model", time.time() + 900)
    requests = []

    def request(url, headers, payload, timeout):
        requests.append((headers, payload))
        response = {"status": "completed", "output_text": "Antwort"}
        if payload.get("stream"):
            event = json.dumps({"type": "response.completed", "response": response})
            return 200, f"data: {event}\r\n\r\n"
        return 200, json.dumps(response)

    monkeypatch.setattr(service, "_post_json", request)
    service.connection = "chatgpt"
    assert service.analyze("OPENAI_API_KEY=sk-fixture-secret") == (True, "Antwort")
    assert service.chat([{"role": "system", "content": "Hinweis"}]) == (True, "Antwort")
    for headers, payload in requests:
        assert headers["Authorization"] == "Bearer fixture-oauth"
        assert payload["model"] == "account-model"
        assert payload["stream"] is True and payload["store"] is False
        assert "max_output_tokens" not in payload
        assert isinstance(payload["input"], list)
    assert "sk-fixture-secret" not in str(requests[0][1])
    assert all(item["role"] != "system" for item in requests[1][1]["input"])
    service.set_account()
    assert not service.is_available()
    assert service.analyze("test")[0] is False
    assert len(requests) == 2
    service.connection = "api"
    assert service.analyze("test") == (True, "Antwort")
    assert requests[-1][0]["Authorization"] == "Bearer fixture-api-key"
    assert "max_output_tokens" in requests[-1][1]


def test_account_model_catalog_and_truncated_stream(monkeypatch):
    service = AiOnlineService()
    models = {
        "models": [
            {"slug": "model1", "display_name": "Model 1", "visibility": "list"},
            {"slug": "internal", "display_name": "Internal", "visibility": "hidden"},
        ]
    }

    def transport(url, headers, payload, timeout):
        assert headers["Authorization"] == "Bearer account"
        if url == OPENAI_MODELS_URL:
            assert payload is None
            return 200, json.dumps(models)
        return 200, 'data: {"type":"response.output_text.delta","delta":"test"}\n\n'

    monkeypatch.setattr(service, "_post_json", transport)
    assert service.account_models("account") == {"model1": "Model 1"}
    service.connection = "chatgpt"
    service.set_account("account", "model1", time.time() + 300)
    assert service.analyze("test")[0] is False


def test_reasoning_is_sent_only_when_the_selected_model_supports_it(monkeypatch):
    service = AiOnlineService()
    service.api_key = "key"
    service.default_model = "gpt-6.2-sol"
    service.api_reasoning = "high"
    sent = []

    def transport(url, headers, payload, timeout):
        sent.append(payload)
        result = {"status": "completed", "output_text": "Antwort"}
        if payload.get("stream"):
            event = json.dumps({"type": "response.completed", "response": result})
            return 200, f"data: {event}\n\n"
        return 200, json.dumps(result)

    monkeypatch.setattr(service, "_post_json", transport)
    assert service.chat([{"role": "user", "content": "Prompt"}])[0]
    assert sent[-1]["reasoning"] == {"effort": "high"}
    assert sent[-1]["max_output_tokens"] >= 25_000

    service.default_model = "gpt-4.1-mini"
    assert service.analyze("Prompt")[0]
    assert "reasoning" not in sent[-1]

    service.connection = "chatgpt"
    service.set_account("oauth", "gpt-6-luna", time.time() + 300, "none")
    assert service.analyze("Prompt")[0]
    assert sent[-1]["reasoning"] == {"effort": "none"}
    assert "max_output_tokens" not in sent[-1]

    service.set_account("oauth", "gpt-6.2-sol", time.time() + 300, "none")
    assert service.analyze("Prompt")[0]
    assert "reasoning" not in sent[-1]


def test_oauth_browser_redirects_use_only_the_login_endpoint(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(
        chad_account, "_open_system_browser", lambda url: opened.append(url) or True
    )
    account = chad_account.ChatGPTAccount(None, tmp_path, lambda: None)
    account._mode = "signin"

    def process(url):
        reader, writer = os.pipe()
        try:
            os.write(writer, (json.dumps({"browser": url}) + "\n").encode())
            os.close(writer)
            account._read(reader)
        finally:
            os.close(reader)

    process("https://auth.openai.com/api/accounts/authorize?state=test")
    with pytest.raises(ValueError):
        process("https://auth.openai.com.example.invalid/api/accounts/authorize")
    assert opened == ["https://auth.openai.com/api/accounts/authorize?state=test"]


def test_helper_uses_netmon_keyring_and_clears_tokens_on_sign_out(
    tmp_path, monkeypatch, capsys
):
    storage = {}

    def lookup(_schema, attrs, _cancel):
        assert attrs == {"application": "netmon", "provider": "chatgpt-account"}
        return storage.get("record")

    def save(_schema, attrs, _collection, label, value, _cancel):
        assert attrs["application"] == "netmon"
        assert label == "NetMonRoots – ChatGPT"
        storage["record"] = value
        return True

    monkeypatch.setattr(
        chad_account_helper,
        "_secret_service",
        lambda: SimpleNamespace(
            password_lookup_sync=lookup,
            password_store_sync=save,
            COLLECTION_DEFAULT="default",
        ),
    )
    account = {
        "client_id": "oaiapp_fixture",
        "subject": "fixture",
        "email": "fixture@example.invalid",
        "scopes": sorted(chad_account_helper.PLAN),
        "id_token": "fixture-identity",
        "refresh_token": "fixture-refresh",
        "access_token": "fixture-access",
        "expires_at": int(time.time()) + 300,
    }
    monkeypatch.setattr(
        chad_account_helper, "_authorize", lambda *a, **k: account.copy()
    )
    monkeypatch.setattr(chad_account_helper, "_revoke", lambda *a, **k: True)
    lock = tmp_path / "account.lock"
    chad_account_helper.main("signin", lock, None)
    signed_in = json.loads(capsys.readouterr().out)
    assert signed_in["access"] == "fixture-access"
    assert "fixture-refresh" not in str(signed_in)
    chad_account_helper.main("signout", lock, account["client_id"])
    signed_out = json.loads(capsys.readouterr().out)
    assert signed_out["signed_in"] is False and signed_out["access"] == ""
    assert "fixture-refresh" not in storage["record"]


def test_chad_settings_switch_between_saved_api_key_and_account(monkeypatch, tmp_path):
    class Account:
        accounts = {}
        selected = ""
        expires = 0
        access = ""
        message = ""
        busy = False
        signing_in = False
        signed_in = False

        def __init__(self, _frame, _directory, changed):
            self.changed = changed

        def set_enabled(self, enabled):
            if not enabled:
                self.access = ""

        def sign_in(self):
            self.accounts = {"account": "Local test account"}
            self.selected = "account"
            self.signed_in = True
            self.access = "test-token"
            self.expires = time.time() + 300
            self.changed()

        def sign_out(self):
            self.access = ""
            self.signed_in = False
            self.changed()

        def open_usage(self):
            pytest.fail("Test must not open an external connection")

        def close(self):
            self.access = ""

    monkeypatch.setattr(chad_connection, "ChatGPTAccount", Account)
    root = tk.Tk()
    frame = ttk.Frame(root)
    frame.pack()
    service = AiOnlineService()
    service.api_key = "existing-key"
    monkeypatch.setattr(
        service, "account_models", lambda _token: {"gpt-6-luna": "ChatGPT model"}
    )
    app = SimpleNamespace(
        ai_online_service=service,
        netmon_state_dir=str(tmp_path),
        settings={},
        tr=lambda _key, fallback: fallback,
        refresh_chad_runtime_status=lambda: None,
        chad_model_choices=["gpt-4.1-mini"],
        save_settings=lambda **_kwargs: None,
    )
    for name in (
        "openai_api_key_var",
        "chad_model_var",
        "chad_analysis_status_var",
    ):
        setattr(app, name, tk.StringVar(master=root))
    for name in (
        "chad_enabled_var",
        "var_auto_switch_to_chad",
        "var_chad_preview_popup",
    ):
        setattr(app, name, tk.BooleanVar(master=root, value=True))
    for name in (
        "paste_api_key_from_clipboard",
        "save_ai_config",
        "load_ai_config",
        "clear_api_key",
        "delete_saved_api_key",
        "apply_chad_model_selection",
    ):
        setattr(app, name, lambda *_args: None)
    try:
        app.chad_model_var.set("gpt-4.1-mini")
        selectors_frame = ttk.Frame(root)
        selectors_frame.pack()
        selectors = ChadModelSelectors(app, selectors_frame)
        app.refresh_chad_runtime_status = selectors.refresh

        def apply_model(*_args):
            service.default_model = app.chad_model_var.get()
            service.api_reasoning = app.settings.get("chad_api_reasoning", "")
            selectors.refresh()

        app.apply_chad_model_selection = apply_model
        build_chad_settings_connection(app, frame)
        controls = app.chad_connection_controls
        root.update()
        assert app.openai_api_key_entry.winfo_ismapped()
        assert selectors.reasoning.instate(["disabled"])
        selectors.model.set("GPT-6.2 Sol")
        selectors.model.event_generate("<<ComboboxSelected>>")
        root.update()
        assert app.chad_model_var.get() == "gpt-6.2-sol"
        assert app.chad_model_combo.get() == "gpt-6.2-sol"
        selectors.reasoning.set("Hoch")
        selectors.reasoning.event_generate("<<ComboboxSelected>>")
        root.update()
        assert service.api_reasoning == "high"
        controls.provider_buttons[1].invoke()
        root.update()
        assert controls.account_frame.winfo_ismapped()
        assert not app.openai_api_key_entry.winfo_ismapped()
        assert not service.is_available()
        controls.sign_in.invoke()
        deadline = time.monotonic() + 2
        while not service.is_available() and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        assert service.is_available()
        assert service.active_model() == "gpt-6-luna"
        assert selectors.model.get() == "ChatGPT model"
        selectors.reasoning.set("Aus")
        selectors.reasoning.event_generate("<<ComboboxSelected>>")
        root.update()
        assert app.settings["chad_account_reasoning"] == "none"
        controls.sign_out.invoke()
        assert not service.is_available()
        assert not controls.models and controls._model_request is None
        controls.provider_buttons[0].invoke()
        root.update()
        assert app.openai_api_key_entry.winfo_ismapped()
        assert app.settings["chad_connection"] == "api"
        assert service.api_key == "existing-key"
        assert selectors.model.get() == "GPT-6.2 Sol"
        assert selectors.reasoning.get() == "Hoch"
    finally:
        root.destroy()
