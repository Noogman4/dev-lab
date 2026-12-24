from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tarfile
import tempfile
from threading import Event, current_thread, main_thread
from types import SimpleNamespace

import pytest

from netmon.features import web_browser_launcher, web_browser_updates
from netmon.modules.secure_browser import (
    browser_audio,
    container_launcher,
    container_migration,
    sandbox,
    session,
)
from netmon.modules.secure_browser.service import SecureBrowserService
from tools.secure_browser_manager import browser_container_builder as builder


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://user@host.test/",
        "https://[bad",
        "https://host.test:0/",
        "https://host.test/\n",
        "https://ho%73t.test/",
    ],
)
def test_url_validation_rejects_non_web_and_ambiguous_authorities(url):
    with pytest.raises(sandbox.BrowserSandboxError):
        sandbox._check_url(url)


def test_plan_uses_private_paths_and_starts_firefox_without_capabilities():
    url = "https://host.test/article?a=3&b=5#text"
    sandbox._check_url(url)
    command = sandbox._sandbox_command(3, 4, 5, 7, 8, url, {"resolv.conf": 6})
    assert command[:4] == [
        sandbox._BWRAP,
        "--unshare-user",
        "--unshare-net",
        "--unshare-pid",
    ]
    mounts = [
        (command[i + 1], command[i + 2])
        for i, flag in enumerate(command)
        if flag in {"--bind", "--bind-fd"}
    ]
    assert mounts == [("4", "/home/browser/profile"), ("5", "/home/browser/Downloads")]
    assert command[command.index("--cap-drop") + 1] == "ALL"
    assert not {
        "--cap-add",
        "--uid",
        "--gid",
        "DISPLAY",
        "XAUTHORITY",
        "/tmp/.X11-unix",
        "PULSE_SERVER",
    }.intersection(command)
    assert command[command.index("/run/browser/wayland-0") - 2 :][:3] == [
        "--ro-bind-fd",
        "7",
        "/run/browser/wayland-0",
    ]
    assert command[-6:] == [
        "--",
        "/browser/firefox",
        "--profile",
        "/home/browser/profile",
        "--new-tab",
        url,
    ]


@pytest.mark.parametrize("with_audio", [False, True])
def test_browser_launch_passes_only_the_private_audio_socket(
    tmp_path, monkeypatch, with_audio
):
    browser = tmp_path / "firefox"
    browser.mkdir()
    for binary in ("firefox", "firefox-bin"):
        (browser / binary).touch(mode=0o700)
    bus_dir = tmp_path / "bus"
    bus_dir.mkdir(mode=0o700)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    bus = bus_dir / "private-bus"
    wayland = tmp_path / "wayland"
    monkeypatch.setattr(sandbox, "_require_network_tools", lambda: None)

    @contextmanager
    def fake_launch(_stack, command, descriptors):
        assert ("PULSE_SERVER" in command) == with_audio
        assert (browser_audio.CLIENT_SOCKET in command) == with_audio
        assert "/run/user" not in " ".join(command)
        assert "/dev/snd" not in command
        for path, target in (
            (wayland, "/run/browser/wayland-0"),
            (bus, "/run/browser/private-bus"),
        ):
            index = command.index(target)
            assert command[index - 2] == "--ro-bind-fd"
            fd = int(command[index - 1])
            assert fd in descriptors
            assert os.path.samestat(os.fstat(fd), path.stat())
            assert str(path) not in command
        if with_audio:
            socket_index = command.index(browser_audio.CLIENT_SOCKET)
            assert command[socket_index - 2 : socket_index] == [
                "--ro-bind-fd",
                str(audio_fd),
            ]
            assert command[command.index("PULSE_SERVER") + 1] == (
                f"unix:{browser_audio.CLIENT_SOCKET}"
            )
            config_index = command.index("/etc/pulse/client.conf")
            config_fd = int(command[config_index - 1])
            assert config_fd in descriptors
            assert audio_fd in descriptors
            assert os.pread(config_fd, 4096, 0).decode() == browser_audio.CLIENT_CONFIG
        else:
            assert "/etc/pulse/client.conf" not in command
        yield object()

    monkeypatch.setattr(sandbox, "_networked_browser", fake_launch)
    with ExitStack() as stack:
        for path in (wayland, bus):
            server = stack.enter_context(socket.socket(socket.AF_UNIX))
            server.bind(str(path))
        private_audio = stack.enter_context(socket.socket(socket.AF_UNIX))
        audio_fd = private_audio.fileno() if with_audio else None
        with sandbox._launch_link(
            browser, state, wayland, bus, "https://example.test/", audio_fd=audio_fd
        ):
            pass


def test_pinned_display_requires_a_socket_and_rejects_symlinks(tmp_path):
    plain_file = tmp_path / "regular"
    plain_file.touch()
    link = tmp_path / "link"
    with socket.socket(socket.AF_UNIX) as server, ExitStack() as stack:
        path = tmp_path / "wayland"
        server.bind(str(path))
        link.symlink_to(path)
        for candidate in (plain_file, link):
            with pytest.raises(sandbox.BrowserSandboxError):
                sandbox._pin_socket(stack, candidate)


@pytest.mark.parametrize("available", [True, False])
def test_session_uses_desktop_runtime_for_playback(
    tmp_path, monkeypatch, caplog, available
):
    desktop_runtime = tmp_path / "desktop"
    desktop_runtime.mkdir(mode=0o700)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(desktop_runtime))

    @contextmanager
    def fake_playback(bwrap, runtime):
        assert bwrap == Path(sandbox._BWRAP)
        assert runtime == desktop_runtime
        if not available:
            raise FileNotFoundError("Audio socket missing")
        yield 123

    monkeypatch.setattr(browser_audio, "playback_socket", fake_playback)
    with session._playback_socket() as audio_fd:
        assert audio_fd == (123 if available else None)
    assert ("startet ohne Ton" in caplog.text) == (not available)


@pytest.mark.parametrize(
    ("update_version", "use_update"),
    [(None, False), ("153.8.0", False), ("153.10.0", True)],
)
def test_internal_browser_uses_only_a_current_managed_esr_update(
    tmp_path, monkeypatch, update_version, use_update
):
    bundled = tmp_path / "bundled"
    update = tmp_path / "update"
    bundled.mkdir()
    (bundled / "platform.ini").write_text("[Build]\nMilestone=153.9.0\n")
    if update_version:
        update.mkdir()
        (update / "platform.ini").write_text(f"[Build]\nMilestone={update_version}\n")
    monkeypatch.setattr(session, "FIREFOX_DIR", bundled)
    monkeypatch.setattr(session, "FIREFOX_UPDATE_DIR", update)
    monkeypatch.setattr(session.mozilla_esr_apt, "active_runtime", lambda: None)
    monkeypatch.setattr(session, "_managed_runtime", lambda path: path)
    assert session._internal_browser_runtime(bundled) == (
        update if use_update else bundled
    )


def test_browser_branding_is_mounted_read_only_inside_the_sandbox():
    command = sandbox._sandbox_command(
        3,
        4,
        5,
        8,
        9,
        "https://example.org/",
        {},
        chrome=(6, 7),
    )
    chrome = command.index("/home/browser/profile/chrome")
    icon = command.index("/etc/netmon-browser.png")
    assert chrome > command.index("/home/browser/profile")
    assert command[chrome - 2 : chrome] == ["--ro-bind-fd", "6"]
    assert command[icon - 2 : icon] == ["--ro-bind-data", "7"]


def test_secure_browser_pilot_preserves_profile_and_domain_policy(tmp_path):
    source = tmp_path / "firefox-source"
    source.mkdir()
    (source / "firefox").touch(mode=0o755)
    spec = builder.ContainerSpec(
        name="Pilot",
        path=tmp_path / "Pilot",
        allowed_domains=["example.test"],
        source_firefox_dir=source,
        icon_mode="default",
        sandboxed=True,
    )
    menu = builder.create_container(spec, tmp_path / "applications")
    start = spec.path / "start.sh"
    policies_path = spec.path / "policies.json"
    original = policies_path.read_bytes()
    loaded = container_launcher._container_policies(spec.path)["policies"]
    assert loaded["WebsiteFilter"] == json.loads(original)["policies"]["WebsiteFilter"]
    assert loaded["DefaultDownloadDirectory"] == "${home}/Downloads"
    assert policies_path.read_bytes() == original
    assert builder.SANDBOX_MODULE in start.read_text()
    assert builder.parse_desktop_exec_target(menu) == start
    found = builder.discover_container(spec.path / "firefox" / "firefox")
    assert found.profile_path == spec.path / "profile"
    assert (
        builder.build_existing_start_script(found, found.profile_path)
        == start.read_text()
    )

    policies_path.write_text('{"policies": {}}')
    with pytest.raises(sandbox.BrowserSandboxError, match="aktiven Domainfilter"):
        container_launcher._container_policies(spec.path)


def test_secure_browser_starts_its_policy_homepage_without_netmon_chrome():
    command = sandbox._sandbox_command(
        3,
        4,
        5,
        7,
        8,
        None,
        {"firefox/policies/policies.json": 6},
    )
    assert command[-5:] == [
        "--",
        "/browser/firefox",
        "--profile",
        "/home/browser/profile",
        "--no-remote",
    ]
    assert "/etc/firefox/policies/policies.json" in command
    assert "/home/browser/profile/chrome" not in command


def test_secure_browser_tab_creates_a_sandboxed_browser_in_compatible_mode(
    tmp_path, monkeypatch
):
    runtime = tmp_path / "firefox-runtime"
    runtime.mkdir()
    for binary in ("firefox", "firefox-bin"):
        (runtime / binary).touch(mode=0o755)
    (runtime / "platform.ini").write_text("[Build]\nMilestone=153.9.0\n")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(session, "FIREFOX_DIR", runtime)
    monkeypatch.setattr(session, "_managed_runtime", lambda path: path)
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("DISPLAY", ":42")
    monkeypatch.setattr(session, "_WESTON", sys.executable)
    monkeypatch.setattr(sandbox, "_require_network_tools", lambda: None)
    service = SecureBrowserService()
    base = tmp_path / "containers"
    monkeypatch.setattr(service, "get_default_base_dir", lambda: base)
    container = base / "firefox-Test"
    options = {
        "name": container.name,
        "homepage_url": "https://example.test/",
        "allowed_domains": ["example.test"],
        "target_dir": container,
        "menu_name": "Test",
        "new_tab_url": "about:blank",
        "icon_mode": "default",
        "security_profile": "Compatible",
        "enable_website_filter": False,
    }

    result = service.execute_create_apply(**options)
    assert result["ok"], result
    starter = container / "start.sh"
    assert builder.detect_start_command(starter) == builder.SANDBOX_START_COMMAND
    (desktop,) = (home / ".local/share/applications").glob("*.desktop")
    assert builder.parse_desktop_exec_target(desktop) == starter
    policies = container_launcher._container_policies(container)["policies"]
    assert "WebsiteFilter" not in policies
    assert policies["DisableTelemetry"] is True


def test_secure_browser_migration_backs_up_closed_profile_before_switching(
    tmp_path, monkeypatch
):
    runtime = tmp_path / "firefox-source"
    runtime.mkdir()
    (runtime / "firefox").touch(mode=0o755)
    (runtime / "platform.ini").write_text("[Build]\nMilestone=153.9.0\n")
    (runtime / "application.ini").write_text(
        "[App]\nVersion=153.7.0\nBuildID=20261103151912\n"
    )
    spec = builder.ContainerSpec(
        name="Migration",
        path=tmp_path / "Migration",
        allowed_domains=["example.test"],
        source_firefox_dir=runtime,
        icon_mode="default",
    )
    desktop = builder.create_container(spec, tmp_path / "applications")
    profile = spec.path / "profile"
    (profile / ".parentlock").touch()
    compatibility = profile / "compatibility.ini"
    compatibility.write_text(
        "[Compatibility]\nLastVersion=153.7.1_20261103151912/20261103151912\n"
    )
    marker = profile / "fixture.txt"
    marker.write_text("Existing profile data")
    original = (spec.path / "start.sh").read_bytes()
    original_desktop = desktop.read_bytes()
    monkeypatch.setattr(
        container_migration.session, "_managed_runtime", lambda _: runtime
    )
    monkeypatch.setattr(
        container_migration.session, "_check_display_requirements", lambda: None
    )
    monkeypatch.setattr(sandbox, "_require_network_tools", lambda: None)

    with pytest.raises(sandbox.BrowserSandboxError, match="älter als das Profil"):
        container_migration.migrate_container(spec.path, apply=True)
    compatibility.write_text(
        "[Compatibility]\nLastVersion=153.7.0_20261103151912/20261103151912\n"
    )
    container_migration.migrate_container(spec.path)
    assert not (spec.path / "backups").exists()
    assert (spec.path / "start.sh").read_bytes() == original

    with subprocess.Popen(
        [
            sys.executable,
            "-B",
            "-c",
            "import fcntl, sys; f = open(sys.argv[1], 'r+'); fcntl.lockf(f, fcntl.LOCK_EX); print('locked', flush=True); sys.stdin.read()",
            str(profile / ".parentlock"),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as locked:
        try:
            assert locked.stdout.readline().strip() == b"locked"
            with pytest.raises(sandbox.BrowserSandboxError, match="noch geöffnet"):
                container_migration.migrate_container(spec.path, apply=True)
        finally:
            locked.stdin.close()

    container_migration.migrate_container(spec.path, apply=True)
    (archive,) = (spec.path / "backups").glob("*/*.tar.gz")
    assert archive.stat().st_mode & 0o077 == 0
    with tarfile.open(archive, "r:gz") as saved:
        assert saved.extractfile("start.sh").read() == original
        assert saved.extractfile("profile/fixture.txt").read() == marker.read_bytes()
    assert (
        builder.detect_start_command(spec.path / "start.sh")
        == builder.SANDBOX_START_COMMAND
    )
    assert desktop.read_bytes() == original_desktop


@pytest.mark.parametrize("network_outcome", ["ready", "failed", "lost"])
def test_browser_waits_for_isolated_network_without_fallback(
    monkeypatch, network_outcome
):
    calls = []

    class Browser:
        def poll(self):
            assert os.read(self.start_fd, 1) == b"1"
            if network_outcome == "lost":
                return None
            return 0

    class Network:
        started = False

        def poll(self):
            if network_outcome == "failed" or (
                network_outcome == "lost" and self.started
            ):
                return 1
            self.started = True
            return None

    browser = Browser()

    def user_namespace(_stack, pid):
        assert pid == 2001
        return 3001, 3002

    @contextmanager
    def process(args, fds):
        calls.append(args[0])
        if args[0] == sandbox._BWRAP:
            info_fd, start_fd = fds
            os.write(info_fd, json.dumps({"child-pid": 2001}).encode())
            browser.start_fd = os.dup(start_fd)
            try:
                yield browser
            finally:
                if network_outcome == "failed":
                    assert not select.select([browser.start_fd], [], [], 0)[0]
                os.close(browser.start_fd)
        else:
            assert args[:5] == [
                sandbox._NSENTER,
                "--user=/proc/self/fd/3002",
                "--preserve-credentials",
                "--",
                sandbox._SLIRP,
            ]
            assert "--disable-host-loopback" in args and "--enable-seccomp" in args
            assert "--enable-sandbox" in args and "--netns-type=path" in args
            assert args[-2:] == ["/proc/self/fd/3001", "tap0"]
            assert fds[-2:] == (3001, 3002)
            assert not select.select([browser.start_fd], [], [], 0)[0]
            if network_outcome != "failed":
                os.write(fds[0], b"1")
            yield Network()

    monkeypatch.setattr(sandbox, "_network_user_namespace", user_namespace)
    monkeypatch.setattr(sandbox, "_process", process)

    def install_filter(net_ns, user_ns):
        assert (net_ns, user_ns) == (3001, 3002)
        assert not select.select([browser.start_fd], [], [], 0)[0]
        calls.append("filter")

    monkeypatch.setattr(sandbox, "_install_network_filter", install_filter)

    def start_and_poll():
        monitor, notifier = socket.socketpair()
        with monitor, notifier, ExitStack() as stack:
            monkeypatch.setattr(
                sandbox.network_policy, "host_network_monitor", lambda: monitor
            )
            with sandbox._networked_browser(stack, [sandbox._BWRAP], ()) as processes:
                assert sandbox._browser_running(*processes) is False

    if network_outcome == "ready":
        start_and_poll()
    else:
        with pytest.raises(sandbox.BrowserSandboxError, match="Browser-Netzwerk"):
            start_and_poll()
    assert calls == [sandbox._BWRAP, "filter", sandbox._NSENTER]


def test_launcher_declines_the_regular_session_bus_before_starting(monkeypatch):
    monkeypatch.setattr(sandbox.os, "getuid", lambda: 1001)
    monkeypatch.setattr(
        subprocess, "Popen", lambda *_a, **_kw: pytest.fail("Started a browser")
    )
    with pytest.raises(sandbox.BrowserSandboxError, match="eigenen D-Bus"):
        sandbox.run_link(
            Path("/firefox"),
            Path("/netmon"),
            Path("/wayland"),
            Path("/run/user/1001/bus"),
            "https://example.test/",
        )


def test_missing_network_tool_fails_before_starting_any_process(monkeypatch):
    monkeypatch.setattr(sandbox.os, "getuid", lambda: 1001)
    monkeypatch.setattr(
        sandbox.os, "access", lambda path, _mode: path == sandbox._BWRAP
    )
    monkeypatch.setattr(
        subprocess, "Popen", lambda *_a, **_kw: pytest.fail("Started a browser")
    )
    with pytest.raises(sandbox.BrowserSandboxError, match="slirp4netns"):
        sandbox.run_link(
            Path("/firefox"),
            Path("/netmon"),
            Path("/wayland"),
            Path("/netmon/session/private-bus"),
            "https://example.test/",
        )


@pytest.fixture
def x11_runtime(monkeypatch):
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    monkeypatch.setenv("DISPLAY", ":42")
    monkeypatch.setenv("XAUTHORITY", "/test/Xauthority")
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr(session, "_WESTON", sys.executable)
    with tempfile.TemporaryDirectory(prefix="netmon-x11-") as directory:
        monkeypatch.setenv("XDG_RUNTIME_DIR", directory)
        yield Path(directory)


def test_x11_display_socket_lifetime_and_environment(x11_runtime, monkeypatch):
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/test/desktop-bus")
    process = SimpleNamespace(poll=lambda: None)

    @contextmanager
    def fake_weston(command, fds, *, env):
        assert command[:6] == [
            session._SETPRIV,
            "--no-new-privs",
            "--pdeathsig",
            "TERM",
            session._WESTON,
            "--backend=x11-backend.so",
        ]
        assert set(command[6:-1]) == {
            "--shell=kiosk-shell.so",
            "--no-config",
            "--use-pixman",
            "--idle-time=0",
            "--socket=wayland-0",
        }
        assert not fds
        runtime = Path(env["XDG_RUNTIME_DIR"])
        assert command[-1] == f"--log={runtime / 'weston.log'}"
        assert runtime.parent == x11_runtime
        assert runtime.stat().st_mode & 0o777 == 0o700
        assert env == {
            **sandbox._HOST_ENV,
            "DISPLAY": ":42",
            "XAUTHORITY": "/test/Xauthority",
            "XDG_RUNTIME_DIR": str(runtime),
        }
        with socket.socket(socket.AF_UNIX) as server:
            server.bind(str(runtime / "wayland-0"))
            server.listen(1)
            yield process

    branded = []
    monkeypatch.setattr(sandbox, "_process", fake_weston)
    monkeypatch.setattr(
        session,
        "_brand_weston_window",
        lambda log, title, _env: branded.append((log, title)),
    )
    with session._display_socket() as (path, display):
        assert path.is_socket()
        assert display is process
        assert branded == [(path.with_name("weston.log"), "NetmonRoots Browser")]
    assert not path.parent.exists()


def test_native_wayland_wins_over_x11(x11_runtime, monkeypatch):
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-native")
    monkeypatch.setattr(
        sandbox, "_process", lambda *_a, **_kw: pytest.fail("Started Weston")
    )
    expected = x11_runtime / "wayland-native"
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(str(expected))
        session._check_display_requirements()
        with session._display_socket() as (path, display):
            assert path == expected
            assert display is None
        assert path.is_socket()


def test_x11_display_reports_missing_weston(x11_runtime, monkeypatch):
    monkeypatch.setattr(session, "_WESTON", str(x11_runtime / "weston"))
    with pytest.raises(session.X11DisplayError, match="fehlt weston"):
        session._check_display_requirements()
    with pytest.raises(session.X11DisplayError, match="fehlt weston"):
        with session._display_socket():
            pytest.fail("Started without Weston")
    assert not list(x11_runtime.iterdir())


@pytest.mark.parametrize(
    ("status", "timeout", "match"),
    [(1, 12, "Status 1"), (None, 0, "keinen Wayland-Socket")],
)
def test_failed_x11_display_cleans_up(x11_runtime, monkeypatch, status, timeout, match):
    closed = []

    @contextmanager
    def fake_weston(_command, _fds, *, env):
        try:
            yield SimpleNamespace(poll=lambda: status)
        finally:
            closed.append(Path(env["XDG_RUNTIME_DIR"]))

    monkeypatch.setattr(sandbox, "_process", fake_weston)
    monkeypatch.setattr(sandbox, "_START_TIMEOUT", timeout)
    with pytest.raises(session.X11DisplayError, match=match):
        with session._display_socket():
            pytest.fail("Started without a display")
    assert len(closed) == 1 and not closed[0].exists()


def test_x11_metadata_targets_only_the_window_reported_by_weston(tmp_path, monkeypatch):
    log = tmp_path / "weston.log"
    log.write_text("[10:00:00.000] x11 output 1024x600, window id 2097157\n")
    calls = []

    def runner(command, **kwargs):
        assert kwargs["env"] == {"DISPLAY": ":42"}
        calls.append(command)

    monkeypatch.setattr(session.subprocess, "run", runner)
    session._brand_weston_window(log, "NetmonRoots Browser", {"DISPLAY": ":42"})
    [command] = calls
    assert command[:3] == ["/usr/bin/python3", "-I", "-B"]
    assert Path(command[3]).name == "x11_window.py"
    assert command[4:] == [
        "2097157",
        "NetmonRoots Browser",
        str(sandbox._BROWSER_ICON),
    ]


def test_x11_metadata_skips_a_log_without_a_window_id(tmp_path, monkeypatch):
    log = tmp_path / "weston.log"
    log.write_text("Unrelated compositor log entry\n")
    monkeypatch.setattr(
        session.subprocess, "run", lambda *_a, **_kw: pytest.fail("Changed a window")
    )
    session._brand_weston_window(log, "NetmonRoots Browser", {})


@pytest.mark.parametrize(
    ("fallback", "remote", "expected"),
    [
        (True, None, "Ersatzversion"),
        (False, None, ""),
        (False, "153.9.0esr", ""),
        (False, "153.10.0esr", "Firefox ESR 153.10.0 ist verfügbar"),
    ],
)
def test_menu_runtime_warning(monkeypatch, fallback, remote, expected):
    def lookup():
        if remote is None:
            raise OSError("offline")
        return remote

    monkeypatch.setattr(
        web_browser_updates, "installed_status", lambda: ((153, 9, 0), fallback)
    )
    monkeypatch.setattr(web_browser_updates, "latest_esr_release", lookup)
    result = web_browser_launcher._startup_warning()
    if expected:
        assert expected in result
    else:
        assert not result


def test_menu_starts_the_browser_before_waiting_for_the_warning(monkeypatch):
    started = Event()
    warned = Event()

    def open_browser(url, *, wait):
        assert url == "https://netmonroots.com/" and wait
        started.set()
        assert warned.wait(5)

    def lookup():
        assert started.wait(5)
        return "Firefox-Update verfügbar"

    def show_warning(title, detail):
        assert current_thread() is main_thread()
        assert title == "NetMonRoots Browser"
        assert detail == "Firefox-Update verfügbar"
        warned.set()

    monkeypatch.setattr(web_browser_launcher, "_startup_warning", lookup)
    monkeypatch.setattr(web_browser_launcher.messagebox, "showwarning", show_warning)
    web_browser_launcher._run_browser(
        SimpleNamespace(open=open_browser, close=warned.set)
    )
