"""Include the Suite radio's own AppArmor attachment and package hooks."""

from pathlib import Path
import shutil
import subprocess
import sys

from netmon_browser_apparmor_packaging import ROOT, _append_hook

FIRST_PROFILE_VERSION = "1.1.30"
PROFILE_PATH = "usr/share/netmon/apparmor/netmon-suite-radio"
LIFECYCLE_PATH = "usr/share/netmon/radio/manage-profile"
LAUNCHER_PATH = "usr/lib/netmon/radio/bwrap"


def stage_radio_apparmor(stage):
    assets = ROOT / "packaging/radio"
    for source, relative, mode in (
        ("netmon-suite-radio.apparmor", PROFILE_PATH, 0o644),
        ("manage-profile", LIFECYCLE_PATH, 0o644),
        ("bwrap", LAUNCHER_PATH, 0o755),
    ):
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(assets / source, target)
        target.chmod(mode)

    configure = f"/bin/sh /{LIFECYCLE_PATH} configure"
    remove = f"/bin/sh /{LIFECYCLE_PATH} remove"
    _append_hook(
        stage,
        "postinst",
        f"""if [ -z "${{DPKG_ROOT:-}}" ]; then
  case "${{1:-}}" in
    configure|abort-remove|abort-deconfigure|abort-upgrade) {configure} ;;
  esac
fi""",
    )
    _append_hook(
        stage,
        "prerm",
        f"""if [ -z "${{DPKG_ROOT:-}}" ]; then
  case "${{1:-}}" in
    remove|deconfigure) {remove} ;;
    upgrade)
      if [ -n "${{2:-}}" ] && /usr/bin/dpkg --compare-versions "$2" lt {FIRST_PROFILE_VERSION}; then
        {remove}
      fi
      ;;
  esac
fi""",
    )


def check_radio_apparmor(stage):
    runtime = stage / "usr/lib/netmon"
    # Import the module as the installed Suite launcher sees it, even in staging.
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            """
import os
from pathlib import Path
import sys

runtime = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(runtime))
from netmon.core import radio_sandbox

expected = runtime / "radio/bwrap"
if not Path(radio_sandbox.__file__).resolve().is_relative_to(runtime):
    raise RuntimeError("Radio-Sandbox fehlt in der Suite.")
if radio_sandbox.BWRAP != expected or not os.access(expected, os.X_OK):
    raise RuntimeError("Suite verwendet den AppArmor-Starter für Radio nicht.")
""",
            str(runtime),
        ],
        check=True,
    )


if __name__ == "__main__":
    stage = Path(sys.argv[1])
    stage_radio_apparmor(stage)
    check_radio_apparmor(stage)
