"""Check the FreshClam button without touching host services or signatures."""

from types import SimpleNamespace

import pytest

from netmon.features import clamav_controller as controller

ONCE = "clamav-freshclam-once.service"
DAEMON = "clamav-freshclam.service"
SYSTEMCTL = ["/usr/bin/systemctl", "--system", "--no-ask-password"]
SUDO_SYSTEMCTL = ["sudo", "-n", "--", *SYSTEMCTL]


@pytest.fixture
def update(monkeypatch, tmp_path):
    logs, panels, calls, auth = [], [], [], []
    scenario = SimpleNamespace(
        calls=calls,
        logs=logs,
        panels=panels,
        auth=auth,
        authorized=True,
        units={DAEMON: ("loaded", "inactive"), ONCE: ("loaded", "inactive")},
        service_result=(0, ""),
        bus_error="",
        version_result=(0, "ClamAV 1.5.5/28209/Sat Dec 12 07:27:29 2026"),
    )

    def ensure_sudo_session(reason):
        auth.append(reason)
        return scenario.authorized

    scenario.app = SimpleNamespace(
        security_clamav_update_running=False,
        log=logs.append,
        log_safe=logs.append,
        ensure_sudo_session=ensure_sudo_session,
    )

    class InlineThread:
        def __init__(self, target, daemon):
            self.target = target

        def start(self):
            self.target()

    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[0] == "/usr/bin/env":
            assert cmd[:6] == ["/usr/bin/env", "-i", "LC_ALL=C", *SYSTEMCTL]
            if scenario.bus_error:
                return 1, scenario.bus_error
            load, active = scenario.units[cmd[-1]]
            return int(load == "not-found"), f"LoadState={load}\nActiveState={active}"
        if cmd[0] == "sudo":
            assert cmd[:6] == SUDO_SYSTEMCTL
            assert scenario.authorized and scenario.auth
            assert cmd[-1] in {ONCE, DAEMON}
            assert "--config-file" not in cmd and "--datadir" not in cmd
            return scenario.service_result
        assert cmd == [
            "/usr/bin/clamscan",
            "--database",
            controller.CLAMAV_SYSTEM_DATABASE,
            "--version",
        ]
        return scenario.version_result

    monkeypatch.setattr(controller.threading, "Thread", InlineThread)
    monkeypatch.setattr(controller.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(controller, "has_cmd", lambda _name: True)
    monkeypatch.setattr(controller, "run_cmd", run)
    monkeypatch.setattr(
        controller, "update_clamav_panel", lambda _app, **kw: panels.append(kw)
    )
    monkeypatch.setattr(
        controller, "update_clamav_panel_safe", lambda _app, **kw: panels.append(kw)
    )
    private = tmp_path / "private-data"
    monkeypatch.setenv("XDG_DATA_HOME", str(private) + "\ninvalid")
    return scenario


def test_oneshot_updates_system_signatures(update):
    controller.security_clamav_update_async(update.app)
    assert update.auth == ["ClamAV-Signaturupdate"]
    assert update.calls[2] == [*SUDO_SYSTEMCTL, "start", ONCE]
    assert update.calls[3][-1] == "--version"
    assert update.panels[-1] == {"status": "bereit", "signatures": "28209"}
    assert not update.app.security_clamav_update_running


@pytest.mark.parametrize("active_state", ["active", "reloading"])
def test_running_daemon_receives_update_request(update, active_state):
    update.units[DAEMON] = ("loaded", active_state)
    controller.security_clamav_update_async(update.app)
    assert update.calls[1:] == [
        [*SUDO_SYSTEMCTL, "kill", "--kill-who=main", "--signal=SIGUSR1", DAEMON]
    ]
    assert update.panels[-1] == {"status": "Update angefordert"}


def test_older_package_starts_existing_daemon(update):
    update.units[ONCE] = ("not-found", "inactive")
    controller.security_clamav_update_async(update.app)
    assert update.calls[2:] == [[*SUDO_SYSTEMCTL, "start", DAEMON]]
    assert update.panels[-1] == {"status": "Update angefordert"}


@pytest.mark.parametrize("state", ["activating", "deactivating"])
def test_transitioning_daemon_blocks_second_updater(update, state):
    update.units[DAEMON] = ("loaded", state)
    controller.security_clamav_update_async(update.app)
    assert len(update.calls) == 1
    assert update.panels[-1]["status"] == "Fehler"
    assert not update.app.security_clamav_update_running


def test_masked_oneshot_is_not_circumvented(update):
    update.units[ONCE] = ("masked", "inactive")
    controller.security_clamav_update_async(update.app)
    assert len(update.calls) == 2
    assert update.panels[-1]["status"] == "Fehler"


def test_system_bus_failure_stops_before_privileged_action(update):
    update.bus_error = "Failed to connect to bus"
    controller.security_clamav_update_async(update.app)
    assert len(update.calls) == 1
    assert update.panels[-1]["status"] == "Fehler"
    assert "Failed to connect to bus" in update.logs[-1]


@pytest.mark.parametrize(
    ("result", "message"),
    [((1, "Unit start failed"), "Unit start failed"), ((124, ""), "Zeitlimit")],
)
def test_service_failure_does_not_claim_current_signatures(update, result, message):
    update.service_result = result
    controller.security_clamav_update_async(update.app)
    assert len(update.calls) == 3
    assert update.panels[-1]["status"] == "Fehler"
    assert message in update.logs[-1]
    assert not update.app.security_clamav_update_running


def test_service_exit_without_readable_signatures_is_reported(update):
    update.version_result = 0, "ClamAV 1.5.5"
    controller.security_clamav_update_async(update.app)
    assert update.panels[-1]["status"] == "Fehler"
    assert "Systemsignaturen" in update.logs[-1]


def test_cancelled_auth_stops_before_service_commands(update):
    update.authorized = False
    controller.security_clamav_update_async(update.app)
    assert not update.calls
    assert update.panels[-1] == {"status": "Update abgebrochen"}
    assert not update.app.security_clamav_update_running


def test_concurrent_click_does_not_start_second_update(update):
    update.app.security_clamav_update_running = True
    controller.security_clamav_update_async(update.app)
    assert not update.auth
    assert not update.calls
    assert update.app.security_clamav_update_running


def test_root_gui_blocks_update(update, monkeypatch):
    monkeypatch.setattr(controller.os, "geteuid", lambda: 0)
    controller.security_clamav_update_async(update.app)
    assert not update.auth
    assert not update.calls
    assert update.panels[-1]["signatures"] == "Update blockiert"


def test_invalid_expanded_home_is_rejected(monkeypatch):
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(
        controller.os.path, "expanduser", lambda _path: "/home/user\ninvalid"
    )
    with pytest.raises(ValueError, match="Steuerzeichen"):
        controller.clamav_user_database_dir()


def test_scan_prefers_system_daily_db_and_preserves_private_fallback(
    monkeypatch, tmp_path
):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    (private / "daily.cvd").write_bytes(b"old signature")
    system = tmp_path / "system"
    system.mkdir()
    monkeypatch.setattr(controller, "clamav_user_database_dir", lambda: str(private))
    monkeypatch.setattr(controller, "CLAMAV_SYSTEM_DATABASE", str(system))
    app = SimpleNamespace(clamav_database_dir=str(private))
    assert controller.clamav_database_args(app) == ["--database", str(private)]
    (system / "daily.cld").write_bytes(b"new signature")
    assert controller.clamav_database_args(app) == ["--database", str(system)]
    assert (private / "daily.cvd").read_bytes() == b"old signature"
