import os
from pathlib import Path
import subprocess

import pytest


@pytest.mark.parametrize(
    ("hook", "arguments", "action"),
    [
        ("postinst", ["configure", "1.1.29"], "configure"),
        ("postinst", ["abort-upgrade", "1.1.29"], "configure"),
        ("postinst", ["triggered"], ""),
        ("prerm", ["remove"], "remove"),
        ("prerm", ["deconfigure"], "remove"),
        ("prerm", ["upgrade", "1.1.29"], "remove"),
        ("prerm", ["upgrade", "1.1.30"], ""),
        ("prerm", ["upgrade", "1.1.31"], ""),
    ],
)
def test_radio_hook_keeps_existing_steps_and_cleans_downgrades(
    monkeypatch, tmp_path, hook, arguments, action
):
    monkeypatch.syspath_prepend(Path(__file__).resolve().parents[1] / "scripts")
    from netmon_radio_apparmor_packaging import (
        LAUNCHER_PATH,
        LIFECYCLE_PATH,
        PROFILE_PATH,
        stage_radio_apparmor,
    )

    debian = tmp_path / "DEBIAN"
    debian.mkdir()
    existing = debian / hook
    existing.write_text("#!/bin/sh\nset -e\nprintf 'existing\\n'\nexit 0\n")

    stage_radio_apparmor(tmp_path)

    profile = (tmp_path / PROFILE_PATH).read_text()
    assert "profile netmon-suite-radio /usr/lib/netmon/radio/bwrap" in profile
    assert "profile netmon-suite-radio-runtime " in profile
    assert (tmp_path / LAUNCHER_PATH).stat().st_mode & 0o777 == 0o755
    assert (tmp_path / LAUNCHER_PATH).read_text().endswith('exec /usr/bin/bwrap "$@"\n')

    stub = tmp_path / "manager"
    stub.write_text("printf '%s\\n' \"$1\"\n")
    existing.write_text(
        existing.read_text().replace(f"/{LIFECYCLE_PATH}", stub.as_posix())
    )
    run = subprocess.run(
        ["/bin/sh", existing, *arguments],
        env={**os.environ, "DPKG_ROOT": ""},
        capture_output=True,
        text=True,
        check=True,
    )
    assert run.stdout.splitlines() == ["existing"] + ([action] if action else [])
