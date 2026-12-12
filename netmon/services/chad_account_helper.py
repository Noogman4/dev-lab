"""OpenAI OAuth, isolated from the GUI and NetMon settings."""

import base64
import fcntl
import hashlib
import json
import os
import re
import secrets
import socket
import sys
import time
import uuid
from collections.abc import Callable
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from select import select
from threading import BoundedSemaphore, Lock, Timer
from typing import Any
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ISSUER = "https://auth.openai.com"
AUTHORIZE = ISSUER + "/api/accounts/authorize"
TOKEN = ISSUER + "/api/accounts/oauth/token"
DISCOVERY = ISSUER + "/.well-known/openid-configuration"
JWKS = ISSUER + "/.well-known/jwks.json"
RESOURCE = "https://api.openai.com/v1"
CALLBACK = "/auth/callback"
_CALLBACK_TIMEOUT = 3.0
_CALLBACK_CONNECTIONS = 8
PLAN = {"resource.invoke", "chatgpt.tokens.use.direct"}
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
ATTRIBUTES = {"application": "netmon", "provider": "chatgpt-account"}
LABEL = "NetMonRoots – ChatGPT"
EXPIRED = {
    "invalid_grant",
    "invalid_refresh_token",
    "token_expired",
    "refresh_token_expired",
    "refresh_token_invalidated",
    "refresh_token_reused",
}


class AccountError(Exception):
    pass


class AccountCancelled(Exception):
    pass


def _never_cancelled() -> bool:
    return False


def _ensure_active(cancelled: Callable[[], bool]) -> None:
    if cancelled():
        raise AccountCancelled


def _input_closed() -> bool:
    fd = sys.stdin.fileno()
    return bool(select([fd], [], [], 0)[0] and not os.read(fd, 1))


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self, req: Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


def _request(
    url: str, form: dict[str, str] | None = None
) -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json"}
    data = None
    if form is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urlencode(form).encode("ascii")
    try:
        response = build_opener(_NoRedirect()).open(
            Request(url, data=data, headers=headers), timeout=8
        )
    except HTTPError as error:
        response = error
    with response:
        body = response.read(256 * 1024 + 1)
        if len(body) > 256 * 1024:
            raise ValueError("Oversized OpenAI response")
        try:
            payload = json.loads(body) if body else {}
        except ValueError:
            payload = {}
        return response.code, payload if isinstance(payload, dict) else {}


def _token(value: Any) -> str:
    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,16384}", value):
        return value
    return ""


def _client(value: str) -> bool:
    return re.fullmatch(r"oaiapp_[A-Za-z0-9_-]{1,200}", value) is not None


def _verify_identity(
    id_token: str,
    client_id: str,
    nonce: str,
    *,
    cancelled: Callable[[], bool] = _never_cancelled,
) -> dict[str, Any]:
    import jwt  # type: ignore[import-not-found]

    _ensure_active(cancelled)
    status, keys = _request(JWKS)
    if status != 200 or not isinstance(keys.get("keys"), list):
        raise AccountError("ChatGPT-Anmeldung konnte nicht geprüft werden.")
    try:
        header = jwt.get_unverified_header(id_token)
        kid = header.get("kid")
        if not isinstance(kid, str) or not kid or header.get("alg") != "RS256":
            raise ValueError("Invalid signing header")
        matches = [
            item
            for item in keys["keys"]
            if isinstance(item, dict)
            and item.get("kid") == kid
            and item.get("kty") == "RSA"
            and item.get("use", "sig") == "sig"
            and item.get("alg", "RS256") == "RS256"
        ]
        if len(matches) != 1:
            raise ValueError("Invalid signing key")
        claims = jwt.decode(
            id_token,
            jwt.PyJWK(matches[0], algorithm="RS256").key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=client_id,
            options={"require": ["sub", "exp", "iat", "nonce"]},
            leeway=5,
        )
        audiences = claims["aud"]
        if (
            claims["nonce"] != nonce
            or not isinstance(claims["sub"], str)
            or not claims["sub"]
            or (
                isinstance(audiences, list)
                and len(audiences) > 1
                and claims.get("azp") != client_id
            )
            or ("azp" in claims and claims["azp"] != client_id)
        ):
            raise ValueError("Invalid identity claims")
    except (jwt.PyJWTError, TypeError, ValueError, KeyError):
        raise AccountError("ChatGPT-Anmeldung konnte nicht geprüft werden.") from None
    return claims


def _close_callback(incoming: socket.socket) -> None:
    with suppress(OSError):
        incoming.shutdown(socket.SHUT_RDWR)


class _Loopback(ThreadingHTTPServer):
    def __init__(self, state: str) -> None:
        super().__init__(("127.0.0.1", 0), _Callback)
        self.host = f"127.0.0.1:{self.server_port}"
        self.redirect_uri = f"http://{self.host}{CALLBACK}"
        self.state = state
        self.result: dict[str, str] | None = None
        self.result_lock = Lock()
        self.slots = BoundedSemaphore(_CALLBACK_CONNECTIONS)
        self.timeout = 0.25

    def process_request(self, incoming: Any, address: Any) -> None:
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(incoming)
            return
        try:
            super().process_request(incoming, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, incoming: Any, address: Any) -> None:
        # Close the connection after a fixed interval even if bytes keep arriving.
        deadline = Timer(_CALLBACK_TIMEOUT, _close_callback, args=(incoming,))
        try:
            try:
                deadline.start()
            except RuntimeError:
                self.shutdown_request(incoming)
                return
            super().process_request_thread(incoming, address)
        finally:
            deadline.cancel()
            self.slots.release()

    def handle_error(self, request: Any, client_address: Any) -> None:
        pass  # A malformed local request must not disclose callback parameters.


class _Callback(BaseHTTPRequestHandler):
    server: _Loopback

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def do_GET(self) -> None:
        try:
            target = urlsplit(self.path)
            query = parse_qs(target.query, keep_blank_values=True, max_num_fields=20)
            valid = (
                self.headers.get_all("Host") == [self.server.host]
                and target.path == CALLBACK
                and not (target.scheme or target.netloc or target.fragment)
                and all(len(values) == 1 for values in query.values())
                and secrets.compare_digest(
                    query.get("state", [""])[0].encode(), self.server.state.encode()
                )
            )
        except (UnicodeError, ValueError):
            valid = False
        if valid:
            with self.server.result_lock:
                if self.server.result is None:
                    try:
                        self._reply(
                            200,
                            "Kehre zum NetMonRoots zurück. Du kannst diesen Tab schließen.",
                        )
                    finally:
                        self.server.result = {
                            key: values[0] for key, values in query.items()
                        }
                    return
        self._reply(400, "Ungültige Rückmeldung. Kehre zum Reader zurück.")

    def _reply(self, status: int, message: str) -> None:
        body = message.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)


def _write(**payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=True), flush=True)


def _authorize(
    host_id: str,
    client_id: str,
    previous: dict[str, Any],
    *,
    cancelled: Callable[[], bool] = _never_cancelled,
) -> dict[str, Any]:
    _ensure_active(cancelled)
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
    with _Loopback(state) as server:
        redirect_uri = server.redirect_uri
        params = {
            "client_id": client_id or "dynamic_agent_client",
            "ext_agent_host_id": host_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": SCOPES,
            "resource": RESOURCE,
            "state": state,
            "nonce": nonce,
            "code_challenge_method": "S256",
            "code_challenge": challenge.decode().rstrip("="),
        }
        if not client_id:
            params["agent_name_hint"] = "NetMonRoots"
        elif previous.get("id_token"):
            params["id_token_hint"] = previous["id_token"]
        if client_id and previous.get("id_token") and not _plan(previous):
            params["prompt"] = "consent"
        _write(browser=AUTHORIZE + "?" + urlencode(params))
        until = time.monotonic() + 180
        while server.result is None and time.monotonic() < until and not cancelled():
            server.handle_request()
        result = server.result
    _ensure_active(cancelled)
    if result is None:
        raise AccountError("Die ChatGPT-Anmeldung hat zu lange gedauert.")
    if "error" in result:
        raise AccountError("ChatGPT-Anmeldung oder Freigabe wurde abgebrochen.")
    issued = result.get("client_id", client_id)
    code = result.get("code", "")
    if (
        not code
        or len(code) > 8_192
        or not _client(issued)
        or (client_id and issued != client_id)
    ):
        raise AccountError("Ungültige Rückmeldung von der ChatGPT-Anmeldung.")
    _ensure_active(cancelled)
    status, payload = _request(
        TOKEN,
        {
            "grant_type": "authorization_code",
            "client_id": issued,
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
            "resource": RESOURCE,
        },
    )
    id_token = _token(payload.get("id_token"))
    if status != 200 or not id_token:
        raise AccountError("Die ChatGPT-Anmeldung konnte nicht abgeschlossen werden.")
    claims = _verify_identity(id_token, issued, nonce, cancelled=cancelled)
    if previous and claims["sub"] != previous["subject"]:
        raise AccountError("Das gewählte Konto passt nicht zum gespeicherten Konto.")
    email = claims.get("email")
    account = {
        "client_id": issued,
        "subject": claims["sub"],
        "email": email[:180] if isinstance(email, str) else "",
        "id_token": id_token,
        "scopes": [],
    }
    _set_tokens(account, payload)
    return account


def _plan(account: dict[str, Any]) -> bool:
    return PLAN.issubset(account.get("scopes", []))


def _set_tokens(account: dict[str, Any], payload: dict[str, Any]) -> None:
    scope = payload.get("scope")
    scopes = scope.split() if isinstance(scope, str) else account["scopes"]
    access = _token(payload.get("access_token"))
    refresh = _token(payload.get("refresh_token"))
    lifetime = payload.get("expires_in")
    if PLAN.issubset(scopes) and (
        not access
        or not refresh
        or type(lifetime) is not int
        or not 0 < lifetime <= 86_400
        or str(payload.get("token_type", "")).lower() != "bearer"
    ):
        raise AccountError("ChatGPT hat keinen vollständigen Kontozugang geliefert.")
    account.update(
        scopes=scopes,
        access_token=access,
        refresh_token=refresh,
        expires_at=int(time.time()) + lifetime if type(lifetime) is int else 0,
    )


def _refresh(account: dict[str, Any], cancelled: Callable[[], bool]) -> str:
    refresh = account.get("refresh_token")
    if (
        not refresh
        or not _plan(account)
        or account.get("expires_at", 0) > time.time() + 45
    ):
        return ""
    _ensure_active(cancelled)
    status, payload = _request(
        TOKEN,
        {
            "grant_type": "refresh_token",
            "client_id": account["client_id"],
            "refresh_token": refresh,
            "resource": RESOURCE,
        },
    )
    if status == 200:
        _set_tokens(account, payload)
        return ""
    if isinstance(payload.get("error"), str) and payload["error"] in EXPIRED:
        _clear_tokens(account)
        return "Die ChatGPT-Sitzung ist abgelaufen. Melde dich erneut an."
    raise AccountError("ChatGPT-Sitzung konnte gerade nicht erneuert werden.")


def _clear_tokens(account: dict[str, Any]) -> None:
    for key in ("access_token", "refresh_token", "id_token", "expires_at", "scopes"):
        account.pop(key, None)


def _revoke(account: dict[str, Any], cancelled: Callable[[], bool]) -> bool:
    refresh = account.get("refresh_token")
    if not refresh:
        return True
    for delay in (0.0, 0.5):
        time.sleep(delay)
        if cancelled():
            return False
        try:
            status, discovery = _request(DISCOVERY)
            endpoint = discovery.get("revocation_endpoint")
            if status != 200 or endpoint != ISSUER + "/api/accounts/oauth/revoke":
                continue
            if cancelled():
                return False
            status, _ = _request(
                endpoint,
                {
                    "token": refresh,
                    "token_type_hint": "refresh_token",
                    "client_id": account["client_id"],
                },
            )
            if status < 500:
                return status == 200
        except (OSError, ValueError):
            pass
    return False


def _account_result(
    records: dict[str, Any], selected: str, message: str, welcome: bool
) -> None:
    accounts = records["accounts"]
    account = accounts.get(selected, {})
    access = _token(account.get("access_token"))
    sendable = access and _plan(account) and account.get("expires_at", 0) > time.time()
    _write(
        accounts=[
            {
                "client_id": entry["client_id"],
                "label": entry["email"] or "ChatGPT-Konto",
                "number": entry["number"],
            }
            for entry in accounts.values()
        ],
        selected=selected,
        signed_in=bool(account.get("id_token")),
        plan=bool(sendable),
        access=access if sendable else "",
        expires=account["expires_at"] if sendable else 0,
        message=message,
        welcome=welcome,
    )


def _secret_service() -> Any:
    import gi  # type: ignore[import-not-found]
    import jwt

    gi.require_version("Secret", "1")
    from gi.repository import Secret  # type: ignore[import-not-found]

    if not jwt.algorithms.has_crypto:
        raise ImportError("RSA support required")
    return Secret


def main(
    operation: str,
    lock_path: Path,
    selected: str | None,
    *,
    test_profile_key: str = "",
    cancelled: Callable[[], bool] = _never_cancelled,
) -> None:
    if operation != "signout":
        _ensure_active(cancelled)
    attributes = ATTRIBUTES
    label = LABEL
    if test_profile_key:
        if not re.fullmatch(r"[0-9a-f]{64}", test_profile_key):
            raise AccountError("Das Testprofil konnte nicht getrennt werden.")
        # Secret Service searches by subset. The provider value itself must
        # differ so the normal lookup cannot match a test profile's item.
        attributes = {
            **ATTRIBUTES,
            "provider": f"chatgpt-account-test:{test_profile_key}",
        }
        label = f"{LABEL} (Testprofil {test_profile_key[:8]})"
    try:
        secret = _secret_service()
    except (ImportError, ValueError):
        raise AccountError(
            "ChatGPT benötigt den Linux-Schlüsselbund und PyJWT mit RSA-Unterstützung."
        ) from None
    lock_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_NOFOLLOW | os.O_CREAT | os.O_RDWR, 0o600)
    with os.fdopen(fd, "r+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise AccountError(
                "In einer anderen NetMon-Instanz läuft ein Kontovorgang."
            ) from None
        saved = secret.password_lookup_sync(None, attributes, None)
        records: dict[str, Any] = (
            json.loads(saved)
            if saved
            else {
                "host_id": uuid.uuid4().urn,
                "active": "",
                "accounts": {},
                "welcomed": False,
            }
        )
        accounts = records["accounts"]
        if selected is None:
            selected = records["active"]
        account = accounts.get(selected, {})
        message = ""
        welcome = False

        def save() -> None:
            if not secret.password_store_sync(
                None,
                attributes,
                secret.COLLECTION_DEFAULT,
                label,
                json.dumps(records, ensure_ascii=True),
                None,
            ):
                raise AccountError(
                    "ChatGPT-Zugang konnte nicht im Schlüsselbund gespeichert werden."
                )

        if operation == "signin":
            _ensure_active(cancelled)
            if not saved:
                save()  # Persist the host identifier before starting registration.
            new = _authorize(records["host_id"], selected, account, cancelled=cancelled)
            _ensure_active(cancelled)
            selected = new["client_id"]
            stored = accounts.get(selected)
            if stored and new["subject"] != stored["subject"]:
                raise AccountError("Die ChatGPT-Kontoidentität stimmt nicht überein.")
            new["number"] = stored["number"] if stored else len(accounts) + 1
            accounts[selected] = new
            records["active"] = selected
            welcome = _plan(new) and not records["welcomed"]
            records["welcomed"] = records["welcomed"] or welcome
            save()
        elif operation in {"load", "select"}:
            before = account.copy()
            try:
                message = _refresh(account, cancelled)
            except (OSError, ValueError, AccountError):
                message = "ChatGPT-Sitzung konnte gerade nicht erneuert werden."
            if operation == "select" and account and not cancelled():
                records["active"] = selected
                save()
            elif account != before:
                # A request already sent can rotate the refresh token. Store it
                # even if the UI has disabled online access in the meantime.
                save()
        elif operation == "signout" and account:
            revoked = _revoke(account, cancelled)
            _clear_tokens(account)
            save()
            message = (
                "Bei ChatGPT abgemeldet."
                if revoked
                else "Lokal abgemeldet. Bitte trenne NetMonRoots auch in den ChatGPT-Einstellungen."
            )
        _account_result(records, selected, message, welcome)


if __name__ == "__main__":
    try:
        mode, lock_file, *ids = sys.argv[1:]
        test_profile_key = ""
        if ids and ids[0].startswith("--test-profile-key="):
            test_profile_key = ids.pop(0).partition("=")[2]
        if bool(os.environ.get("NETMON_TEST_PROFILE")) != bool(test_profile_key):
            raise AccountError(
                "Das Testprofil konnte nicht vom normalen Konto getrennt werden."
            )
        main(
            mode,
            Path(lock_file),
            ids[0] if ids else None,
            test_profile_key=test_profile_key,
            cancelled=_input_closed,
        )
    except AccountCancelled:
        pass
    except AccountError as error:
        _write(error=str(error))
    except Exception:
        _write(
            error="ChatGPT-Zugang konnte nicht geöffnet werden. Prüfe Verbindung und Linux-Schlüsselbund."
        )
