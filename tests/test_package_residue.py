import io
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from netmon.core import package_residue


def test_scan_classifies_only_config_files_and_protects_active_kernels(monkeypatch):
    rows = [
        ("linux-image-99.0.0-42-generic", "ii ", "1"),
        ("linux-image-99.0.0-41-generic", "rc ", "1"),
        ("linux-modules-nvidia-580-99.0.0-42-generic", "rc ", "1"),
        ("linux-modules-99.0.0-43-generic", "rc ", "1"),
        ("example:amd64", "rc ", "1"),
        ("half-installed", "rH ", "1"),
    ]
    monkeypatch.setattr(package_residue, "_package_states", lambda: rows)
    monkeypatch.setattr(
        package_residue.os,
        "uname",
        lambda: SimpleNamespace(release="99.0.0-43-generic"),
    )
    assert {item.package: item.group for item in package_residue.scan()} == {
        "linux-image-99.0.0-41-generic": "old_kernel",
        "linux-modules-nvidia-580-99.0.0-42-generic": "installed_kernel",
        "linux-modules-99.0.0-43-generic": "running_kernel",
        "example:amd64": "configuration",
    }


def test_scan_protects_kernels_with_debian_release_names(monkeypatch):
    rows = [
        ("linux-image-6.12.63+deb13-amd64", "rc ", "1"),
        ("linux-image-unsigned-6.12.71+deb13-amd64", "ii ", "1"),
        ("linux-headers-6.12.71+deb13-amd64", "rc ", "1"),
    ]
    monkeypatch.setattr(package_residue, "_package_states", lambda: rows)
    monkeypatch.setattr(
        package_residue.os,
        "uname",
        lambda: SimpleNamespace(release="6.12.63+deb13-amd64"),
    )
    assert {item.package: item.group for item in package_residue.scan()} == {
        "linux-image-6.12.63+deb13-amd64": "running_kernel",
        "linux-headers-6.12.71+deb13-amd64": "installed_kernel",
    }


@pytest.mark.parametrize(
    "output",
    [
        "Purg example [1]\nRemv unrelated [2]\n",
        "Purg extra [1]\n",
        "Purg example:i386 [1]\n",
        "Reading package lists...\n",
    ],
)
def test_preview_rejects_an_unconfirmed_or_extra_package_action(monkeypatch, output):
    item = package_residue.Residue("example:amd64", "1", "configuration")
    monkeypatch.setattr(package_residue, "scan", lambda: [item])
    monkeypatch.setattr(package_residue, "_read_command", lambda _cmd: output)
    with pytest.raises(ValueError):
        package_residue.preview([item])


def test_privileged_purge_rechecks_the_selection_and_keeps_frontend_locked(monkeypatch):
    item = package_residue.Residue("example:amd64", "1", "configuration")
    locks = []
    commands = []

    @contextmanager
    def lock(name):
        locks.append(name)
        try:
            yield
        finally:
            locks.pop()

    def scan():
        assert locks == ["lock-frontend", "lock"]
        return [item]

    def simulate(argv):
        assert locks == ["lock-frontend", "lock"]
        commands.append(argv)
        return "Purg example [1]\n"

    def run(argv, **kwargs):
        assert locks == ["lock-frontend"]
        assert kwargs["env"]["DPKG_FRONTEND_LOCKED"] == "1"
        commands.append(argv)

    monkeypatch.setattr(package_residue, "_dpkg_lock", lock)
    monkeypatch.setattr(package_residue, "scan", scan)
    monkeypatch.setattr(package_residue, "_read_command", simulate)
    monkeypatch.setattr(package_residue.subprocess, "run", run)

    with pytest.raises(ValueError, match="checked again"):
        package_residue._purge(
            [package_residue.Residue("example:amd64", "2", "configuration")]
        )
    assert commands == []

    package_residue._purge([item])
    assert commands == [
        ["/usr/bin/apt-get", "-s", "purge", "--", "example:amd64"],
        ["/usr/bin/dpkg", "--purge", "--", "example:amd64"],
    ]
    assert locks == []


def test_running_kernel_and_invalid_helper_arguments_are_refused(monkeypatch):
    item = package_residue.Residue(
        "linux-image-99.0.0-43-generic", "1", "running_kernel"
    )
    monkeypatch.setattr(package_residue, "scan", lambda: [item])
    with pytest.raises(ValueError, match="checked again"):
        package_residue.preview([item])
    with pytest.raises(ValueError, match="Invalid package"):
        package_residue._read_selection(
            io.BytesIO(
                b'[{"package":"--pending","version":"1","group":"configuration"}]'
            )
        )
