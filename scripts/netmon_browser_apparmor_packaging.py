"""Include the browser AppArmor policy in either NetMon DEB build."""

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = "usr/share/netmon/apparmor/netmon-browser"
LIFECYCLE_PATH = "usr/share/netmon/apparmor/manage-profile"
LAUNCHER_PATH = "usr/lib/netmon/browser/bwrap"
SECURE_BROWSER_BWRAP = Path(
    "runtime/lib/python3.12/site-packages/secure_browser/resources/bwrap"
)


def _append_hook(stage, hook, action):
    path = stage / "DEBIAN" / hook
    source = "#!/bin/sh\nset -e"
    if path.exists():
        source = path.read_text().rstrip()
        if not source.endswith("\nexit 0"):
            raise ValueError(f"Unerwartetes Ende von {hook}")
        source = source.removesuffix("\nexit 0")
    path.write_text(f"{source}\n{action}\nexit 0\n")
    path.chmod(0o755)


def _stage_hooks(stage, lifecycle, profile=None):
    profile_arg = f" /{profile}" if profile is not None else ""
    for hook, arguments, action in (
        ("postinst", "configure|abort-remove|abort-deconfigure", "configure"),
        ("prerm", "remove|deconfigure", "remove"),
    ):
        _append_hook(
            stage,
            hook,
            f'case "${{1:-}}" in\n  {arguments}) /bin/sh /{lifecycle} {action}{profile_arg} ;;\nesac',
        )


def _stage_runtime_removal(stage):
    _append_hook(
        stage,
        "prerm",
        """if [ "${1:-}" = remove ]; then
  /usr/bin/python3 -I - <<'NETMON_ESR_CLEANUP'
from pathlib import Path
import runpy
import stat
import sys

helper = Path("/usr/lib/netmon/netmon/core/mozilla_esr_apt.py")
for parent in reversed(helper.parents):
    info = parent.lstat()
    if info.st_uid != 0 or info.st_mode & 0o022 or not stat.S_ISDIR(info.st_mode):
        sys.exit("NetMon: Ungeschütztes Verzeichnis des ESR-Helfers.")
info = helper.lstat()
if (info.st_uid != 0 or info.st_mode & 0o022 or info.st_nlink != 1
        or not stat.S_ISREG(info.st_mode)):
    sys.exit("NetMon: Ungeschützter ESR-Helfer.")
try:
    runpy.run_path(str(helper))["_remove_cached_runtime"]()
except BlockingIOError:
    sys.exit("NetMon: Nach Abschluss des Firefox-Updates erneut entfernen.")
except (OSError, RuntimeError) as exc:
    sys.exit(f"NetMon: Firefox-Kopien konnten nicht entfernt werden: {exc}")
NETMON_ESR_CLEANUP
fi""",
    )


def stage_browser_apparmor(stage):
    profile, lifecycle, launcher = (
        stage / PROFILE_PATH,
        stage / LIFECYCLE_PATH,
        stage / LAUNCHER_PATH,
    )
    profile.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "packaging/netmon-browser.apparmor", profile)
    shutil.copyfile(ROOT / "packaging/netmon-browser-apparmor.sh", lifecycle)
    for path in (profile, lifecycle):
        path.chmod(0o644)
    launcher.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "packaging/netmon-browser-bwrap", launcher)
    launcher.chmod(0o755)
    _stage_runtime_removal(stage)
    _stage_hooks(stage, LIFECYCLE_PATH)


def stage_secure_browser_apparmor(stage, runtime):
    runtime = Path(runtime)
    launcher = runtime / SECURE_BROWSER_BWRAP
    if not (stage / launcher).is_file():
        return {}
    profile_name = runtime.name
    directory = Path("usr/share") / profile_name / "apparmor"
    profile = directory / profile_name
    lifecycle = directory / "manage-profile"
    (stage / directory).mkdir(parents=True, exist_ok=True)
    for parent in (directory.parent, directory):
        (stage / parent).chmod(0o755)
    policy_source = "packaging/secure-browser.apparmor"
    lifecycle_source = "packaging/netmon-browser-apparmor.sh"
    policy = (ROOT / policy_source).read_text()
    (stage / profile).write_text(
        policy.replace("@PROFILE@", profile_name).replace("@LAUNCHER@", f"/{launcher}")
    )
    shutil.copyfile(ROOT / lifecycle_source, stage / lifecycle)
    for path in (profile, lifecycle):
        (stage / path).chmod(0o644)
    _stage_hooks(stage, lifecycle, profile)
    return {
        profile.as_posix(): stage / profile,
        lifecycle.as_posix(): stage / lifecycle,
        launcher.as_posix(): stage / launcher,
    }


if __name__ == "__main__":
    stage_browser_apparmor(Path(sys.argv[1]))
