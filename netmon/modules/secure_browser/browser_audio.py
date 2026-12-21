"""Pass only playback PCM from a private PulseAudio server to the desktop.

Based on the Secure Browser's Firefox audio helper. Keep this copy local so
the NetMonRoots Browser can run without the separate Secure Browser package.
"""

from __future__ import annotations

import json
import os
import selectors
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

RUNTIME = "/run/audio"
SOCKET = f"{RUNTIME}/pulse/native"
FIFO = "/tmp/playback.pcm"
SINK = "netmon_browser_output"
CLIENT_CONFIG = "autospawn = no\nenable-shm = no\n"
CLIENT_SOCKET = "/run/browser/pulse/native"
CONFIG = "/etc/browser-audio"
WIREPLUMBER_DATA = "/usr/share/wireplumber"
POLICY_SCRIPTS = ("create-item.lua", "policy-node.lua", "access/access-default.lua")
AUDIO_TOOLS = ("pipewire", "pipewire-pulse", "wireplumber", "pactl")


def _configurations() -> dict[str, str]:
    spa = """context.spa-libs = {
 audio.convert.* = audioconvert/libspa-audioconvert
 support.* = support/libspa-support
}
"""
    sink_args = (
        f"module-pipe-sink file={FIFO} sink_name={SINK} "
        "format=s16le rate=48000 channels=2 channel_map=front-left,front-right"
    )
    return {
        "pipewire.conf": """context.properties = {
 core.daemon = true core.name = pipewire-0 support.dbus = false
}
context.modules = [
 { name = libpipewire-module-protocol-native }
 { name = libpipewire-module-metadata }
 { name = libpipewire-module-spa-node-factory }
 { name = libpipewire-module-client-node }
 { name = libpipewire-module-access }
 { name = libpipewire-module-adapter }
 { name = libpipewire-module-link-factory }
 { name = libpipewire-module-session-manager }
]
context.objects = [
 { factory = spa-node-factory args = {
   factory.name = support.node.driver node.name = Private-Driver
   node.group = pipewire.dummy priority.driver = 20000
 } }
]
"""
        + spa,
        "pipewire-pulse.conf": """context.properties = { support.dbus = false }
context.modules = [
 { name = libpipewire-module-protocol-native }
 { name = libpipewire-module-client-node }
 { name = libpipewire-module-adapter }
 { name = libpipewire-module-metadata }
 { name = libpipewire-module-protocol-pulse }
]
"""
        + spa
        + f"""pulse.properties = {{
 server.address = [ "unix:{SOCKET}" ]
 pulse.allow-module-loading = false
}}
pulse.cmd = [
 {{ cmd = "load-module" args = "{sink_args}" }}
]
""",
        "wireplumber.conf": """context.properties = {
 support.dbus = false wireplumber.export-core = false
}
wireplumber.components = [
 { name = libwireplumber-module-lua-scripting, type = module }
 { name = libwireplumber-module-metadata, type = module }
 { name = libwireplumber-module-si-node, type = module }
 { name = libwireplumber-module-si-audio-adapter, type = module }
 { name = libwireplumber-module-si-standard-link, type = module }
 { name = libwireplumber-module-si-audio-endpoint, type = module }
 { name = libwireplumber-module-default-nodes-api, type = module }
 { name = libwireplumber-module-default-nodes, type = module }
 { name = libwireplumber-module-mixer-api, type = module }
 { name = create-item.lua, type = script/lua }
 { name = policy-node.lua, type = script/lua }
 { name = access/access-default.lua, type = script/lua }
]
context.modules = [
 { name = libpipewire-module-protocol-native }
 { name = libpipewire-module-client-node }
 { name = libpipewire-module-adapter }
 { name = libpipewire-module-metadata }
 { name = libpipewire-module-session-manager }
]
"""
        + spa,
        "client.conf": CLIENT_CONFIG,
    }


def _audio_command(bwrap: Path, work: Path) -> list[str]:
    args = [
        str(bwrap),
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/dev/shm",
        "--tmpfs",
        "/tmp",
        "--bind",
        str(work / "runtime"),
        RUNTIME,
        "--ro-bind",
        str(work / "config"),
        CONFIG,
        "--ro-bind",
        str(Path(__file__).resolve()),
        "/worker.py",
    ]
    for path in ("/lib", "/lib64", "/usr/lib"):
        args.extend(("--ro-bind-try", path, path))
    for name in (*AUDIO_TOOLS, "python3"):
        path = Path("/usr/bin") / name
        args.extend(("--ro-bind", str(path.resolve(strict=True)), str(path)))
    for name in POLICY_SCRIPTS:
        path = f"{WIREPLUMBER_DATA}/scripts/{name}"
        args.extend(("--ro-bind", path, path))
    for key, value in {
        "HOME": "/tmp",
        "LC_ALL": "C.UTF-8",
        "XDG_RUNTIME_DIR": RUNTIME,
        "PIPEWIRE_CONFIG_DIR": CONFIG,
        "WIREPLUMBER_CONFIG_DIR": CONFIG,
        "WIREPLUMBER_DATA_DIR": WIREPLUMBER_DATA,
        "PULSE_SERVER": f"unix:{SOCKET}",
        "PULSE_CLIENTCONFIG": f"{CONFIG}/client.conf",
    }.items():
        args.extend(("--setenv", key, value))
    return [*args, "--", "/usr/bin/python3", "-IB", "/worker.py"]


def _stop(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)


def _wait_for(
    check: Callable[[], bool], processes: list[subprocess.Popen[bytes]], name: str
) -> None:
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline and all(p.poll() is None for p in processes):
        if check():
            return
        time.sleep(0.05)
    raise ValueError(f"{name} wurde nicht bereit.")


def _owned_socket(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid()


@contextmanager
def playback_socket(bwrap: Path, desktop_runtime: Path) -> Iterator[int]:
    """Provide a private client socket backed by a one-way playback pipe."""
    pulse_dir = desktop_runtime / "pulse"
    info = pulse_dir.lstat()
    host_socket = pulse_dir / "native"
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o022
        or not _owned_socket(host_socket)
    ):
        raise ValueError("Der lokale PulseAudio-Anschluss ist ungültig.")
    with (
        TemporaryDirectory(prefix="nmw-audio-", dir="/tmp") as directory,
        ExitStack() as stack,
    ):
        work = Path(directory)
        runtime = work / "runtime"
        config = work / "config"
        (runtime / "pulse").mkdir(mode=0o700, parents=True)
        runtime.chmod(0o700)
        config.mkdir()
        for name, contents in _configurations().items():
            (config / name).write_text(contents, encoding="utf-8")
        capsule = subprocess.Popen(
            _audio_command(bwrap, work),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
        )
        stack.callback(_stop, capsule)
        assert capsule.stdout is not None
        stack.callback(capsule.stdout.close)
        _wait_for(
            lambda: (runtime / "ready").is_file(), [capsule], "Privater Audio-Dienst"
        )

        # Pin the socket inode and reject redirects in either directory component.
        runtime_fd = os.open(runtime, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        stack.callback(os.close, runtime_fd)
        pulse_fd = os.open(
            "pulse", os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=runtime_fd
        )
        stack.callback(os.close, pulse_fd)
        socket_fd = os.open("native", os.O_PATH | os.O_NOFOLLOW, dir_fd=pulse_fd)
        stack.callback(os.close, socket_fd)
        info = os.fstat(socket_fd)
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError("Der private Audio-Anschluss ist ungültig.")

        player = subprocess.Popen(
            [
                "/usr/bin/pacat",
                "--playback",
                "--raw",
                f"--server=unix:{host_socket}",
                "--rate=48000",
                "--format=s16le",
                "--channels=2",
                "--client-name=NetMonRoots Browser",
                "--stream-name=NetMonRoots Browser",
            ],
            env={
                "LC_ALL": "C.UTF-8",
                "HOME": "/nonexistent",
                "PULSE_CLIENTCONFIG": str(config / "client.conf"),
            },
            stdin=capsule.stdout,
            stdout=subprocess.DEVNULL,
        )
        stack.callback(_stop, player)
        capsule.stdout.close()
        yield socket_fd


def _list_devices(kind: str) -> list[str]:
    try:
        result = subprocess.run(
            ["/usr/bin/pactl", "--format=json", "list", kind],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=1,
            check=False,
        )
        return (
            [item["name"] for item in json.loads(result.stdout)]
            if result.returncode == 0
            else []
        )
    except (subprocess.TimeoutExpired, ValueError):
        return []


def _worker() -> None:
    with ExitStack() as stack:
        children = []
        for program, ready in (
            ("pipewire", Path(f"{RUNTIME}/pipewire-0")),
            ("wireplumber", None),
            ("pipewire-pulse", Path(SOCKET)),
        ):
            child = subprocess.Popen(
                [f"/usr/bin/{program}", "-c", f"{CONFIG}/{program}.conf"],
                stdout=subprocess.DEVNULL,
            )
            children.append(child)
            stack.callback(_stop, child)
            if ready is not None:
                _wait_for(ready.is_socket, children, program)
        _wait_for(
            lambda: Path(FIFO).exists() and _list_devices("sinks") == [SINK],
            children,
            "Privater Audio-Ausgang",
        )
        if _list_devices("sources") != [f"{SINK}.monitor"]:
            raise ValueError("Unerwartete Quellen am privaten Audio-Dienst.")
        fifo = os.open(FIFO, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        stack.callback(os.close, fifo)
        if not stat.S_ISFIFO(os.fstat(fifo).st_mode):
            raise ValueError("Der private Audio-Ausgabekanal ist ungültig.")
        Path(f"{RUNTIME}/ready").touch(exist_ok=False)
        with selectors.DefaultSelector() as selector:
            selector.register(fifo, selectors.EVENT_READ)
            while all(child.poll() is None for child in children):
                if selector.select(0.2):
                    data = os.read(fifo, 16384)
                    if data:
                        sys.stdout.buffer.write(data)
                        sys.stdout.buffer.flush()
                    else:
                        time.sleep(0.03)
        raise ValueError("Privater Audio-Dienst wurde beendet.")


if __name__ == "__main__":
    _worker()
