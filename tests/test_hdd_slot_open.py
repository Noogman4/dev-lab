"""Synthetic slot identities and mount tables. No device or desktop actions."""

import os
import stat
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from netmon.features import hdd_controller as controller
from tests.test_hdd_mount_security import DEVICE, MAPPER, privileged_calls
from tests.test_hdd_mount_security import kernel as kernel
from tests.test_hdd_mount_security import mount_app as mount_app
from tests.test_hdd_mount_security import unmount_app as unmount_app
from tests.test_hdd_review_regressions import crypt_device


@pytest.fixture
def drive(kernel, unmount_app, monkeypatch):
    state = unmount_app
    app = state.app
    app._open_path_with_xdg_open = Mock(return_value=True)
    app.hdd_info_async = Mock()
    app.hdd_slot_states = [{"mounted": True, "actual_target": "/mnt/stale"}]
    state.notice = Mock()
    monkeypatch.setattr(controller.messagebox, "showinfo", state.notice)
    original = os.stat
    state.directory = SimpleNamespace(st_mode=stat.S_IFDIR, st_dev=os.makedev(8, 17))

    def mounted_stat(path, *args, **kwargs):
        if path == state.target and kwargs.get("follow_symlinks") is False:
            return state.directory
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "stat", mounted_stat)
    yield state
    assert not privileged_calls(kernel)
    assert not state.auth and not state.effects and not state.confirmations
    app.hdd_info_async.assert_not_called()


@pytest.mark.parametrize("encrypted", [False, True])
def test_name_opens_verified_directory_for_clicked_slot(kernel, drive, encrypted):
    app = drive.app
    if encrypted:
        crypt_device(kernel, drive)
        drive.directory.st_dev = kernel.stats[MAPPER][1]
    app.hdd_slots.insert(0, controller.default_hdd_slots()[0])
    app.hdd_slots[1]["slot"] = 2
    controller.hdd_open_slot_async(app, 1)
    app._open_path_with_xdg_open.assert_called_once_with(
        drive.target, label="Synthetic"
    )
    drive.notice.assert_not_called()


@pytest.mark.parametrize(
    "case",
    ["empty", "missing", "locked", "unmounted", "wrong-uuid", "other-mount", "link"],
)
def test_unavailable_drive_never_opens_saved_or_cached_paths(kernel, drive, case):
    if case == "empty":
        drive.app.hdd_slots = controller.default_hdd_slots()
    elif case == "missing":
        del kernel.stats[DEVICE]
    elif case == "locked":
        kernel.node["fstype"] = "crypto_LUKS"
    elif case == "unmounted":
        drive.findmnt_rc = 1
    elif case == "wrong-uuid":
        drive.row["uuid"] = "foreign"
    elif case == "other-mount":
        drive.directory.st_dev = os.makedev(8, 1)
    elif case == "link":
        drive.directory.st_mode = stat.S_IFLNK
    controller.hdd_open_slot_async(drive.app, 0)
    drive.app._open_path_with_xdg_open.assert_not_called()
    drive.notice.assert_called_once()
    if case == "locked":
        assert "locked" in drive.notice.call_args.args[1]


@pytest.mark.parametrize("change", ["assignment", "device", "unmounted"])
def test_change_before_ui_handover_cancels_open(kernel, drive, monkeypatch, change):
    callbacks = []
    monkeypatch.setattr(
        controller, "call_in_ui_thread", lambda _, fn: callbacks.append(fn)
    )
    controller.hdd_open_slot_async(drive.app, 0)
    drive.app._open_path_with_xdg_open.assert_not_called()
    if change == "assignment":
        drive.app.hdd_slots[0]["device_uuid"] = "reassigned"
    elif change == "device":
        del kernel.stats[DEVICE]
    else:
        drive.directory.st_dev = os.makedev(8, 1)
    assert len(callbacks) == 1
    callbacks[0]()
    drive.app._open_path_with_xdg_open.assert_not_called()
    drive.notice.assert_called_once()


def test_missing_file_manager_is_reported(drive):
    drive.app._open_path_with_xdg_open.return_value = False
    controller.hdd_open_slot_async(drive.app, 0)
    assert "file manager" in drive.notice.call_args.args[1]
