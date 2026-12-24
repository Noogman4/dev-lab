#!/usr/bin/python3 -I
"""Read Mozilla's APT repository and install only its verified Firefox ESR DEB."""

from contextlib import contextmanager
from configparser import ConfigParser, Error as ConfigError
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from uuid import uuid4

REPOSITORY = "https://packages.mozilla.org/apt"
FINGERPRINT = "35BAA0B33E9EB396F59CA838C0BA5CE6DC6315A3"
MAINTAINER = "Mozilla <release@mozilla.com>"
PACKAGE = "firefox-esr"
HELPER = "/usr/lib/netmon/netmon/core/mozilla_esr_apt.py"
RUNTIME_STORE = Path("/var/lib/netmon-browser-esr")
ACTIVE_FILE = "active.json"
UPDATE_BOOT_FILE = "update-boot-id"
_ROOT_UID = 0
SYSTEM_ENV = {
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "LC_ALL": "C",
    "DEBIAN_FRONTEND": "noninteractive",
}
MAX_GENERATIONS = 4
MAX_DEB_BYTES = 256 * 1024 * 1024
_VERSION = re.compile(
    r"(?:[0-9]+:)?([0-9]{1,4}\.[0-9]{1,4}(?:\.[0-9]{1,4})?)esr(?:[+~.-][0-9A-Za-z.+~-]{1,64})?"
)
_GENERATION = re.compile(r"runtime-[a-f0-9]{32}")
_BOOT_ID = re.compile(r"[a-f0-9-]{36}")


class RuntimeStateError(RuntimeError):
    """The installed browser runtime state cannot be trusted."""


@dataclass(frozen=True)
class ActiveRuntime:
    version: str
    directory: Path
    boot_id: str


@dataclass(frozen=True)
class Candidate:
    version: str
    architecture: str
    size: int
    sha256: str

    @property
    def release(self):
        version = _VERSION.fullmatch(self.version)
        if version is None:
            raise ValueError("Ungültige Mozilla-ESR-Paketversion.")
        parts = tuple(map(int, version[1].split(".")))
        return (*parts, 0) if len(parts) == 2 else parts


def _command(program, *arguments, repository=None, cwd=None, timeout=45):
    env = SYSTEM_ENV.copy()
    if repository is not None:
        env["APT_CONFIG"] = str(repository / "apt.conf")
    completed = subprocess.run(
        [f"/usr/bin/{program}", *arguments],
        cwd=cwd or repository or "/",
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
        check=False,
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(f"{program}: {detail[-1000:] or completed.returncode}")
    return completed.stdout


def installed_package():
    """Recognize Mozilla's installed package rather than a distro ESR package."""
    try:
        result = _command(
            "dpkg-query", "-W", "-f=${Status}\n${Version}\n${Maintainer}\n", PACKAGE
        )
    except RuntimeError:
        return None
    fields = result.splitlines()
    if (
        len(fields) == 3
        and fields[0] == "install ok installed"
        and fields[2] == MAINTAINER
        and _VERSION.fullmatch(fields[1])
    ):
        return fields[1]
    return None


def _require_installed_suite():
    message = "Firefox-Updates benötigen eine installierte NetMon-Suite."
    try:
        status = _command(
            "dpkg-query", "-W", "-f=${db:Status-Want} ${db:Status-Status}", "netmon"
        )
    except RuntimeError as exc:
        raise RuntimeStateError(message) from exc
    if status not in {"install installed", "hold installed"}:
        raise RuntimeStateError(message)


def newer_than(candidate, installed):
    result = subprocess.run(
        ["/usr/bin/dpkg", "--compare-versions", candidate, "gt", installed],
        cwd="/",
        env=SYSTEM_ENV,
        stdin=subprocess.DEVNULL,
        timeout=5,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("APT-Paketversionen konnten nicht verglichen werden.")
    return result.returncode == 0


@contextmanager
def _repository():
    architecture = _command("dpkg", "--print-architecture").strip()
    if architecture not in {"amd64", "arm64"}:
        raise ValueError(f"Firefox ESR ist für {architecture} hier nicht verfügbar.")
    with TemporaryDirectory(prefix="netmon-mozilla-esr-", dir="/tmp") as directory:
        work = Path(directory)
        if os.geteuid() == 0:
            work.chmod(0o755)  # APT's _apt worker can read the key and the source.
        with urlopen(f"{REPOSITORY}/repo-signing-key.gpg", timeout=15) as response:
            key = response.read(65537)
        if len(key) > 65536 or not key.startswith(
            b"-----BEGIN PGP PUBLIC KEY BLOCK-----"
        ):
            raise ValueError("Mozilla lieferte keinen gültigen APT-Schlüssel.")
        (work / "mozilla.asc").write_bytes(key)
        (work / "status").touch()
        (work / "etc").mkdir()
        (work / "etc" / "parts").mkdir()
        (work / "lists").mkdir()
        (work / "cache").mkdir()
        (work / "etc" / "mozilla.sources").write_text(
            f"Types: deb\nURIs: {REPOSITORY}\nSuites: mozilla\nComponents: main\n"
            f"Architectures: {architecture}\n"
            f"Signed-By: {work}/mozilla.asc {FINGERPRINT}\n",
            encoding="ascii",
        )
        (work / "apt.conf").write_text(
            f'Dir "{work}";\n'
            f'Dir::Etc "{work}/etc";\n'
            'Dir::Etc::Parts "parts";\n'
            'Dir::Etc::main "/dev/null";\n'
            'Dir::Etc::sourcelist "mozilla.sources";\n'
            'Dir::Etc::sourceparts "-";\n'
            'Dir::Etc::trusted "/dev/null";\n'
            'Dir::Etc::trustedparts "-";\n'
            f'Dir::State "{work}";\n'
            'Dir::State::status "status";\n'
            'Dir::State::lists "lists";\n'
            f'Dir::Cache "{work}/cache";\n'
            'Acquire::Languages "none";\n'
            'Acquire::Max-ValidTime "1209600";\n'
            'Acquire::https::Timeout "15";\n'
            'APT::Update::Error-Mode "any";\n',
            encoding="ascii",
        )
        _command("apt-get", "update", repository=work)
        yield work, architecture


def _candidate(work, architecture):
    name = f"{PACKAGE}:{architecture}"
    policy = _command("apt-cache", "policy", name, repository=work)
    match = re.search(r"^\s*Candidate: (\S+)$", policy, re.MULTILINE)
    if match is None or _VERSION.fullmatch(match[1]) is None:
        raise ValueError("Mozilla bietet kein verwendbares Firefox-ESR-Paket an.")
    version = match[1]
    metadata = _command("apt-cache", "show", f"{name}={version}", repository=work)
    paragraphs = metadata.strip().split("\n\n")
    if len(paragraphs) != 1:
        raise ValueError("Mozillas Paketdaten sind mehrdeutig.")
    fields = dict(
        line.split(": ", 1)
        for line in metadata.splitlines()
        if ": " in line and not line[0].isspace()
    )
    size = fields.get("Size", "")
    sha256 = fields.get("SHA256", "")
    if (
        fields.get("Package") != PACKAGE
        or fields.get("Version") != version
        or fields.get("Architecture") != architecture
        or fields.get("Maintainer") != MAINTAINER
        or not re.fullmatch(r"[0-9]{1,9}", size)
        or not 0 < int(size) <= MAX_DEB_BYTES
        or not re.fullmatch(r"[a-f0-9]{64}", sha256)
    ):
        raise ValueError("Mozillas Paketdaten konnten nicht bestätigt werden.")
    return Candidate(version, architecture, int(size), sha256)


def available_package():
    with _repository() as (work, architecture):
        return _candidate(work, architecture)


def runtime_version(directory):
    parser = ConfigParser(interpolation=None)
    try:
        with (directory / "platform.ini").open(encoding="utf-8") as source:
            parser.read_file(source)
        version = parser["Build"]["Milestone"]
        if not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", version):
            raise ValueError
    except (OSError, UnicodeError, ConfigError, KeyError, ValueError) as exc:
        raise RuntimeStateError(
            "Die Firefox-ESR-Version kann nicht geprüft werden."
        ) from exc
    parts = tuple(map(int, version.split(".")))
    return (*parts, 0) if len(parts) == 2 else parts


def _protected_directory(directory):
    info = directory.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != _ROOT_UID
        or info.st_mode & 0o022
    ):
        raise RuntimeStateError("Der NetMon-ESR-Laufzeitordner ist nicht geschützt.")


def _runtime_store(*, create=False):
    for parent in reversed(RUNTIME_STORE.parents):
        _protected_directory(parent)
    if create:
        RUNTIME_STORE.mkdir(mode=0o755, exist_ok=True)
    # Never follow a link or repair permissions on an existing foreign object.
    _protected_directory(RUNTIME_STORE)
    return RUNTIME_STORE


def active_runtime():
    """Read one atomically published selection without taking any update lock."""
    for attempt in range(2):
        try:
            store = _runtime_store()
            data = _read_state_file(store, ACTIVE_FILE)
        except FileNotFoundError:
            return None
        if data is not None:
            break
        if attempt:
            raise RuntimeStateError(
                "Die ESR-Auswahl wurde erneut ersetzt. Bitte erneut prüfen."
            )
    return _parse_selection(store, data)


def _read_state_file(store, name):
    fd = os.open(
        store / name,
        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
    )
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        # A writer may have atomically replaced active.json after os.open.
        if info.st_nlink == 0:
            return None
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != _ROOT_UID
            or info.st_mode & 0o022
            or info.st_nlink != 1
        ):
            raise RuntimeStateError(
                "Die NetMon-ESR-Laufzeitauswahl ist nicht geschützt."
            )
        return source.read(4097)


def _parse_selection(store, data):
    try:
        if len(data) > 4096:
            raise ValueError
        fields = json.loads(data)
        version, name, boot_id = (
            fields["version"],
            fields["runtime"],
            fields["boot_id"],
        )
        if not (
            _VERSION.fullmatch(version)
            and _GENERATION.fullmatch(name)
            and _BOOT_ID.fullmatch(boot_id)
        ):
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise RuntimeStateError("Die NetMon-ESR-Laufzeitauswahl ist ungültig.") from exc
    return ActiveRuntime(version, store / name, boot_id)


@contextmanager
def _update_lock(store):
    fd = os.open(
        store / "update.lock",
        os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
        0o600,
    )
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != _ROOT_UID
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
        ):
            raise RuntimeStateError("Die NetMon-ESR-Updatesperre ist ungültig.")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def _verified_deb(work, candidate):
    downloads = work / "download"
    downloads.mkdir()
    if os.geteuid() == 0:
        apt_uid = pwd.getpwnam("_apt").pw_uid
        os.chown(downloads, apt_uid, -1)
    _command(
        "apt-get",
        "download",
        f"{PACKAGE}:{candidate.architecture}={candidate.version}",
        repository=work,
        cwd=downloads,
        timeout=240,
    )
    archives = list(downloads.glob("firefox-esr_*.deb"))
    if len(archives) != 1:
        raise ValueError("APT hat kein eindeutiges Firefox-ESR-Paket geladen.")
    destination = work / "firefox-esr.deb"
    fd = os.open(
        archives[0], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    )
    with os.fdopen(fd, "rb") as source, destination.open("xb") as target:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != candidate.size:
            raise ValueError("Die Größe des ESR-Pakets stimmt nicht überein.")
        digest = hashlib.sha256()
        remaining = candidate.size
        while remaining:
            block = source.read(min(remaining, 1024 * 1024))
            if not block:
                raise ValueError("Firefox-ESR-Paket ist unvollständig.")
            target.write(block)
            digest.update(block)
            remaining -= len(block)
        if source.read(1) or digest.hexdigest() != candidate.sha256:
            raise ValueError("Die Prüfsumme des ESR-Pakets stimmt nicht überein.")
    return destination


def _sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _stage_runtime(package, staging, candidate):
    # Unpack the already verified vendor package privately. Package scripts are
    # run only by the normal APT installation, never by this extraction.
    _command("dpkg-deb", "--extract", str(package), str(staging), timeout=120)
    runtime = staging
    for component in ("usr", "lib", PACKAGE):
        runtime /= component
        _protected_directory(runtime)

    def walk_error(error):
        raise error

    for root, subdirectories, files in os.walk(runtime, onerror=walk_error):
        directory = Path(root)
        _protected_directory(directory)
        if directory.stat().st_mode & 0o005 != 0o005:
            raise RuntimeStateError("Ein Firefox-Laufzeitordner ist nicht lesbar.")
        for name in subdirectories:
            _protected_directory(directory / name)
        for name in files:
            entry = directory / name
            info = entry.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != _ROOT_UID
                or info.st_nlink != 1
                or info.st_mode & 0o6022
                or not info.st_mode & 0o004
            ):
                raise RuntimeStateError(
                    "Das Mozilla-Paket enthält eine unsichere Laufzeitdatei."
                )
            with entry.open("rb") as source:
                os.fsync(source.fileno())
        _sync_directory(directory)
    for name in ("firefox", "firefox-bin"):
        info = (runtime / name).lstat()
        if not stat.S_ISREG(info.st_mode) or not info.st_mode & 0o001:
            raise RuntimeStateError(
                "Die Firefox-Basis ist nicht vollständig ausführbar."
            )
    if runtime_version(runtime) != candidate.release:
        raise RuntimeStateError(
            "Paketversion und geprüfte Firefox-Basis stimmen nicht überein."
        )
    return runtime


def _boot_id():
    value = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    if not _BOOT_ID.fullmatch(value):
        raise RuntimeStateError("Der Linux-Start kann nicht eindeutig erkannt werden.")
    return value


def _generations(store):
    paths = [path for path in store.iterdir() if _GENERATION.fullmatch(path.name)]
    for path in paths:
        _protected_directory(path)
    return paths


def _prepare_generations(store, previous, boot_id):
    try:
        state = _read_state_file(store, UPDATE_BOOT_FILE) or b""
    except FileNotFoundError:
        state = b""
    last_boot = state.decode("ascii", errors="replace")
    generations = _generations(store)
    # Only the still-active runtime could have been selected since a reboot.
    # Never remove inactive generations during the boot in which we retired them.
    selected = previous.directory if previous else None
    last_activation = previous.boot_id if previous else last_boot
    if _BOOT_ID.fullmatch(last_activation) and last_activation != boot_id:
        for path in generations:
            if path != selected:
                shutil.rmtree(path)
        generations = [path for path in generations if path == selected]
    if last_boot != boot_id:
        _write_state_file(store, UPDATE_BOOT_FILE, boot_id)
    if len(generations) >= MAX_GENERATIONS:
        raise RuntimeStateError(
            "Mehrere Firefox-Kopien sind noch reserviert. Bitte Linux vor dem "
            "nächsten Firefox-Update oder einer Reparatur neu starten."
        )


def _write_state_file(store, name, contents):
    with TemporaryDirectory(prefix=".active-", dir=store) as staging:
        selection = Path(staging) / name
        with selection.open("x", encoding="ascii") as record:
            record.write(contents)
            record.flush()
            os.fchmod(record.fileno(), 0o644)
            os.fsync(record.fileno())
        os.replace(selection, store / name)
    _sync_directory(store)


def _activate_runtime(store, staged, version, boot_id):
    generation = store / f"runtime-{uuid4().hex}"
    staged.rename(generation)
    _sync_directory(store)
    _write_state_file(
        store,
        ACTIVE_FILE,
        json.dumps(
            {"version": version, "runtime": generation.name, "boot_id": boot_id}
        ),
    )


def _remove_cached_runtime():
    """Remove Suite-owned runtime copies during package removal."""
    try:
        store = _runtime_store()
    except FileNotFoundError:
        return
    with _update_lock(store):
        generations = _generations(store)
        (store / ACTIVE_FILE).unlink(missing_ok=True)
        (store / UPDATE_BOOT_FILE).unlink(missing_ok=True)
        for path in generations:
            shutil.rmtree(path)
        _sync_directory(store)


def _install(expected_version, *, repair=False):
    if os.geteuid() != 0 or _VERSION.fullmatch(expected_version) is None:
        raise ValueError(
            "ESR-Installation benötigt Administratorrechte und eine Paketversion."
        )
    with _repository() as (work, architecture):
        candidate = _candidate(work, architecture)
        if candidate.version != expected_version:
            raise ValueError(
                "Mozillas Paketangebot hat sich geändert. Bitte erneut prüfen."
            )
        store = _runtime_store(create=True)
        with _update_lock(store):
            _require_installed_suite()
            installed = installed_package()
            try:
                previous = active_runtime()
            except (OSError, RuntimeStateError):
                # Repair can replace invalid metadata, without deleting any
                # directories that an existing browser may still have open.
                previous = None
            if repair and installed != candidate.version:
                raise ValueError("Die installierte ESR-Version hat sich geändert.")
            versions = (installed, previous.version if previous else None)
            if any(
                version is not None and newer_than(version, candidate.version)
                for version in versions
            ):
                raise ValueError("Die installierte Version ist bereits neuer.")
            boot_id = _boot_id()
            _prepare_generations(store, previous, boot_id)
            package = _verified_deb(work, candidate)
            with TemporaryDirectory(prefix=".prepare-", dir=store) as staging:
                runtime = _stage_runtime(package, Path(staging), candidate)
                if installed != candidate.version or repair:
                    _command(
                        "apt-get",
                        "--yes",
                        "--no-remove",
                        "--no-install-recommends",
                        "-o",
                        "DPkg::Lock::Timeout=30",
                        "-o",
                        "Dpkg::Options::=--force-confold",
                        *(("--reinstall",) if repair else ()),
                        "install",
                        str(package),
                        timeout=None,
                    )
                if installed_package() != candidate.version:
                    raise RuntimeError(
                        "APT meldet das erwartete Mozilla-Paket nicht als installiert."
                    )
                _activate_runtime(store, runtime, candidate.version, boot_id)


def main():
    arguments = sys.argv[1:]
    if len(arguments) not in (1, 2) or arguments[1:] not in ([], ["--repair"]):
        return 2
    try:
        os.umask(0o022)
        _install(arguments[0], repair=len(arguments) == 2)
    except BlockingIOError:
        print("Ein anderes Firefox-ESR-Update läuft bereits.", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
