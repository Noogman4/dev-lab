"""Include the browser AppArmor policy in either NetMon DEB build."""

from pathlib import Path
import shutil
import sys

from read_netmon_version import ROOT

PROFILE_PATH = "usr/share/netmon/apparmor/netmon-browser"
LIFECYCLE_PATH = "usr/share/netmon/apparmor/manage-profile"
LAUNCHER_PATH = "usr/lib/netmon/browser/bwrap"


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

    for hook, arguments, action in (
        ("postinst", "configure|abort-remove|abort-deconfigure", "configure"),
        ("prerm", "remove|deconfigure", "remove"),
    ):
        path = stage / "DEBIAN" / hook
        source = path.read_text().rstrip()
        if not source.endswith("\nexit 0"):
            raise ValueError(f"Unerwartetes Ende von {hook}")
        source = source.removesuffix("\nexit 0")
        path.write_text(
            source
            + f'\ncase "${{1:-}}" in\n  {arguments}) /bin/sh /{LIFECYCLE_PATH} {action} ;;\n'
            + "esac\nexit 0\n"
        )


if __name__ == "__main__":
    stage_browser_apparmor(Path(sys.argv[1]))
