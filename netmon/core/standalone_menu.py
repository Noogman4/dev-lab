"""Per-user application-menu entries for the standalone NetMon apps."""

from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile


@dataclass(frozen=True)
class MenuEntry:
    desktop_id: str
    name: str
    icon: str
    categories: str
    window_class: str


LINUX_READER = MenuEntry(
    "netmon-linux-reader.desktop",
    "NetMonRoots Linux Command Reader",
    "netmon-linux-reader",
    "Education;",
    "NetMon Linux Command Reader",
)
SECURE_BROWSER = MenuEntry(
    "secure-browser.desktop",
    "Secure Browser",
    str(Path(__file__).resolve().parents[1] / "ui/assets/secure-browser.png"),
    "Network;WebBrowser;",
    "secure-browser",
)
NETMON_BROWSER = MenuEntry(
    "netmon-roots-browser.desktop",
    "NetMonRoots Browser",
    str(Path(__file__).resolve().parents[1] / "ui/assets/netmon-roots-browser.png"),
    "Network;WebBrowser;",
    "",
)


_MANAGED = "# NetMonRoots standalone menu entry\n"
_HEADER = re.compile(r"^\[Desktop Entry\][ \t]*\n", re.MULTILINE)
_NO_DISPLAY = re.compile(r"^NoDisplay[ \t]*=.*(?:\n|$)", re.MULTILINE)
_HIDDEN = re.compile(r"^Hidden[ \t]*=.*(?:\n|$)", re.MULTILINE)


def netmon_browser_command():
    root = Path(__file__).resolve().parents[2]
    if root == Path("/usr/lib/netmon"):
        return "/usr/bin/netmon", "--browser"
    return sys.executable, str(root / "netmon/app.py"), "--browser"


def _user_entry_path(entry):
    data_home = Path(os.environ.get("XDG_DATA_HOME", ""))
    if not data_home.is_absolute():
        data_home = Path.home() / ".local/share"
    return data_home / "applications" / entry.desktop_id


def _read_entry(path):
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return None


def _system_entry(entry):
    directories = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    for directory in map(Path, directories.split(":")):
        if directory.is_absolute():
            content = _read_entry(directory / "applications" / entry.desktop_id)
            if content is not None:
                return content
    return None


def _is_visible(content, *, check_launcher=True):
    if content is None:
        return False
    parser = ConfigParser(interpolation=None, delimiters=("=",), strict=False)
    parser.optionxform = str
    try:
        parser.read_string(content)
        main = parser["Desktop Entry"]
        hidden = main.getboolean("Hidden", fallback=False) or main.getboolean(
            "NoDisplay", fallback=False
        )
    except (ConfigError, KeyError, ValueError):
        return False
    executable = main.get("TryExec", "")
    return not hidden and (
        not check_launcher or not executable or shutil.which(executable) is not None
    )


def menu_visible(entry):
    local = _read_entry(_user_entry_path(entry))
    return _is_visible(local if local is not None else _system_entry(entry))


def _entry_string(value):
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def _exec_arg(value):
    value = value.replace("%", "%%")
    if re.fullmatch(r"[A-Za-z0-9_./+-]+", value):
        return value
    quoted = re.sub(r'(["`$\\])', r"\\\1", value)
    return _entry_string(f'"{quoted}"')


def _new_entry(entry, command):
    fields = [
        _MANAGED.rstrip("\n"),
        "[Desktop Entry]",
        "Type=Application",
        f"Name={entry.name}",
        f"Exec={' '.join(_exec_arg(value) for value in command)}",
        f"TryExec={_entry_string(command[0])}",
        f"Icon={_entry_string(entry.icon)}",
        "Terminal=false",
        f"Categories={entry.categories}",
    ]
    if entry.window_class:
        fields.append(f"StartupWMClass={entry.window_class}")
    return "\n".join([*fields, ""])


def _set_visibility(content, visible):
    header = _HEADER.search(content)
    if header is None:
        raise ValueError("The desktop file has no Desktop Entry group.")
    before, body = content[: header.end()], content[header.end() :]
    next_group = re.search(r"^\[", body, re.MULTILINE)
    end = next_group.start() if next_group else len(body)
    main_group = _NO_DISPLAY.sub("", body[:end])
    if visible:
        main_group = _HIDDEN.sub("", main_group)
    visibility = "" if visible else "NoDisplay=true\n"
    return before + visibility + main_group + body[end:]


def refresh_managed_menu_entry(entry):
    """Refresh an older NetMon-generated entry while preserving its visibility."""
    path = _user_entry_path(entry)
    if path.is_symlink():
        return
    local = _read_entry(path)
    if local is None or not local.startswith(_MANAGED):
        return
    system = _system_entry(entry)
    if system is None:
        return
    visible = _is_visible(local, check_launcher=False)
    updated = _set_visibility(_MANAGED + system, visible)
    if updated != local:
        _write_entry(path, updated)


def set_menu_visible(entry, visible, command):
    path = _user_entry_path(entry)
    local = _read_entry(path)
    system = _system_entry(entry)
    if visible and not command:
        raise FileNotFoundError("The standalone app is unavailable.")
    if path.is_symlink() or (path.exists() and local is None):
        raise OSError(f"Cannot update desktop entry: {path}")
    if local is None or local.startswith(_MANAGED):
        if visible and _is_visible(system):
            if local is not None:
                path.unlink()
            return
        if system is not None:
            content = _MANAGED + system
        elif visible:
            content = _new_entry(entry, command)
        elif local is not None:
            content = local
        else:
            return
    else:
        content = local

    _write_entry(path, _set_visibility(content, visible))


def _write_entry(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=".netmon-menu-",
        delete=False,
    ) as temporary:
        try:
            temporary.write(content)
            temporary.close()
            os.replace(temporary.name, path)
        finally:
            Path(temporary.name).unlink(missing_ok=True)
