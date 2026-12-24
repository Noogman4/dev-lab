import json
import queue
import subprocess
import threading
import time
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace

import pytest

import netmon.app as app_module
from netmon.app import App
from netmon.services import networkmanager_connectivity as service
from netmon.ui.tabs.settings_connectivity import build_connectivity_check


def snapshot(
    *, enabled=True, available=True, connectivity=4, network_state=70, primary=""
):
    return service.ConnectivityStatus(
        available,
        enabled,
        "http://check.example.test/status",
        connectivity,
        network_state,
        primary,
    )


def test_busctl_reads_the_system_value_and_changes_only_the_boolean(monkeypatch):
    calls = []
    initial = snapshot(
        enabled=False, primary="/org/freedesktop/NetworkManager/ActiveConnection/1"
    )
    payload = {
        "type": "a{sv}",
        "data": [
            {
                "ConnectivityCheckAvailable": {"type": "b", "data": initial.available},
                "ConnectivityCheckEnabled": {"type": "b", "data": initial.enabled},
                "ConnectivityCheckUri": {"type": "s", "data": initial.uri},
                "Connectivity": {"type": "u", "data": initial.connectivity},
                "State": {"type": "u", "data": initial.network_state},
                "PrimaryConnection": {"type": "o", "data": initial.primary_connection},
            }
        ],
    }

    def run(argv, **options):
        calls.append(argv)
        assert argv[0:2] == ["/usr/bin/busctl", "--system"]
        assert options["timeout"] <= 16
        return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(service.subprocess, "run", run)
    assert service.read_status() == initial
    service.set_enabled(False)
    assert len(calls) == 2
    service.set_enabled(True)
    assert calls[-1][-3:] == ["ConnectivityCheckEnabled", "b", "true"]
    assert "--allow-interactive-authorization=yes" in calls[-1]
    assert all(
        "--allow-interactive-authorization=no" in command for command in calls[:-1]
    )


@pytest.mark.parametrize(
    ("failure", "key"),
    [
        ("Call failed: The name is not activatable", "unavailable"),
        ("Failed to connect to bus: Operation not permitted", "unavailable"),
        ("Failed to set property: Not authorized to perform this operation", "denied"),
        ("Call failed: Connection timed out", "timeout"),
    ],
)
def test_bus_errors_have_distinct_status_messages(monkeypatch, failure, key):
    monkeypatch.setattr(
        service.subprocess,
        "run",
        lambda *_a, **_kw: SimpleNamespace(returncode=1, stderr=failure, stdout=""),
    )
    with pytest.raises(service.ConnectivityError, match=key):
        service.read_status()


def test_subprocess_timeout_is_reported(monkeypatch):
    def time_out(argv, *, timeout, **_):
        raise subprocess.TimeoutExpired(argv, timeout)

    monkeypatch.setattr(service.subprocess, "run", time_out)
    with pytest.raises(service.ConnectivityError, match="timeout"):
        service.read_status()


@pytest.mark.parametrize(
    ("status", "ping_ok", "expected", "ping_count"),
    [
        (snapshot(), False, True, 0),
        (snapshot(enabled=False), False, False, 2),
        (snapshot(enabled=False), True, True, 1),
        (snapshot(available=False), False, False, 2),
        (None, True, True, 1),
    ],
)
def test_internet_probe_checks_ping_if_nm_cannot_verify_internet(
    monkeypatch, status, ping_ok, expected, ping_count
):
    calls = []

    def read():
        if status is None:
            raise service.ConnectivityError("unavailable")
        return status

    def ping(argv, **_):
        calls.append(argv)
        return SimpleNamespace(returncode=0 if ping_ok else 1)

    monkeypatch.setattr(service, "read_status", read)
    monkeypatch.setattr(app_module.subprocess, "run", ping)
    assert App.check_internet(object()) is expected
    assert len(calls) == ping_count
    assert calls == [
        ["ping", "-c", "1", "-W", "1", target]
        for target in ("1.1.1.1", "8.8.8.8")[:ping_count]
    ]


def test_periodic_probe_limits_pings_and_refreshes_on_network_changes(monkeypatch):
    current = snapshot(enabled=False)
    pings = []
    now = 0
    vpn = "wg0"

    def ping(argv, **_):
        pings.append((now, argv[-1]))
        return SimpleNamespace(returncode=1 if now == 0 else 0)

    monkeypatch.setattr(service, "read_status", lambda: current)
    monkeypatch.setattr(service.time, "monotonic", lambda: now)
    monkeypatch.setattr(service.subprocess, "run", ping)
    app = App.__new__(App)
    app._internet_probe_results = queue.SimpleQueue()
    app._internet_probe_pending = False
    app.run_async = lambda worker, **_: worker()

    def refresh():
        return app._refresh_internet_probe(network=(vpn, "eth0"))

    assert refresh() is None
    for now in (3, 15, 30, 59):
        assert refresh() is False
    assert pings == [(0, "1.1.1.1"), (0, "8.8.8.8")]
    now = 60
    assert refresh() is False
    assert refresh() is True
    assert pings[-1] == (60, "1.1.1.1")

    now = 61
    current = snapshot(enabled=False, network_state=60)
    refresh()
    now = 62
    current = snapshot(enabled=False, network_state=60, primary="/connection/2")
    refresh()
    now = 63
    vpn = "wg1"
    assert refresh() is None
    now = 64
    app._invalidate_internet_probe()
    assert refresh() is None
    assert [when for when, _address in pings] == [0, 0, 60, 61, 62, 63, 64]


@pytest.mark.parametrize(
    ("status", "route", "expected"),
    [
        (snapshot(connectivity=3), True, True),
        (snapshot(enabled=False, connectivity=1, network_state=50), True, True),
        (snapshot(enabled=False, network_state=40), True, False),
        (snapshot(enabled=False, network_state=50), False, False),
        (snapshot(connectivity=2), True, False),
    ],
)
def test_vpn_restore_uses_local_readiness_without_the_system_check(
    monkeypatch, status, route, expected
):
    monkeypatch.setattr(service, "read_status", lambda: status)
    monkeypatch.setattr(
        app_module,
        "run_cmd",
        lambda *_a, **_kw: (0, "default via 192.0.2.1" if route else ""),
    )
    clock = iter((0, 0, 2))
    monkeypatch.setattr(app_module.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(app_module.time, "sleep", lambda _seconds: None)
    assert App.wait_for_network_ready(object(), timeout=1) is expected


def test_checkbox_reads_refreshes_and_recovers_from_denial_off_the_tk_thread(
    monkeypatch,
):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk display unavailable")
    owner = threading.get_ident()
    current = snapshot()
    calls = []
    denied = False
    unavailable = False
    workers = []
    block_next_read = threading.Event()
    read_started = threading.Event()
    finish_read = threading.Event()

    def read():
        assert threading.get_ident() != owner
        if block_next_read.is_set():
            block_next_read.clear()
            read_started.set()
            assert finish_read.wait(timeout=3)
        if unavailable:
            raise service.ConnectivityError("unavailable")
        return current

    def write(value):
        nonlocal current
        assert threading.get_ident() != owner
        calls.append(value)
        if denied:
            raise service.ConnectivityError("denied")
        current = snapshot(enabled=value)

    def run_async(callback, **_):
        worker = threading.Thread(target=callback)
        workers.append(worker)
        worker.start()

    def until(predicate, *, timeout=3):
        deadline = time.monotonic() + timeout
        while not predicate():
            root.update()
            assert time.monotonic() < deadline
            time.sleep(0.01)

    try:
        monkeypatch.setattr(service, "read_status", read)
        monkeypatch.setattr(service, "set_enabled", write)
        panel = ttk.Frame(root)
        build_connectivity_check(
            SimpleNamespace(run_async=run_async, tr=lambda _key, fallback: fallback),
            panel,
        )
        row, status = panel.winfo_children()
        check, info = row.winfo_children()
        panel.pack()
        until(lambda: check.instate(["selected", "!disabled"]))
        assert calls == []
        assert panel.pack_slaves() == [row]

        info.focus_force()
        root.update()
        info.event_generate("<Return>")
        popup = next(
            child for child in panel.winfo_children() if isinstance(child, tk.Toplevel)
        )
        explanation, address, close = popup.winfo_children()[0].winfo_children()
        assert "Cloudflare or Google" in explanation.cget("text")
        assert current.uri in address.cget("text")
        info.invoke()
        assert panel.winfo_children().count(popup) == 1
        close.focus_force()
        root.update()
        close.event_generate("<Escape>")
        assert not popup.winfo_exists()
        assert root.focus_lastfor() == info

        panel.pack_forget()
        root.update()
        block_next_read.set()
        panel.pack()
        until(read_started.is_set)
        assert check.instate(["!disabled"])
        check.invoke()
        assert calls == []
        finish_read.set()
        until(lambda: check.instate(["!selected", "!disabled"]))
        assert calls == [False]
        denied = True
        check.invoke()
        until(lambda: "denied" in status.cget("text"))
        assert status in panel.pack_slaves()
        assert check.instate(["!selected", "!disabled"])
        assert calls == [False, True]
        current = snapshot(enabled=True)
        until(lambda: check.instate(["selected", "!disabled"]), timeout=7)
        assert status.cget("text") == ""
        assert panel.pack_slaves() == [row]
        assert calls == [False, True]
        panel.pack_forget()
        root.update()
        current = snapshot(available=False)
        panel.pack()
        until(lambda: "no connectivity check" in status.cget("text"))
        assert check.instate(["disabled"])
        assert info.instate(["!disabled"])
        panel.pack_forget()
        root.update()
        unavailable = True
        panel.pack()
        until(lambda: "system bus is unavailable" in status.cget("text"))
        assert check.instate(["disabled", "alternate"])
    finally:
        finish_read.set()
        root.destroy()
        for worker in workers:
            worker.join(timeout=3)
