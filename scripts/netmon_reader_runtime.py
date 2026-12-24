#!/usr/bin/env python3
"""Inventory and check the system inputs frozen into the AMD64 Command Reader."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
READER = "netmon-linux-reader"
MANIFEST = "packaging/reader-runtime.json"
WHEEL_PINS = "packaging/component-wheels.sha256"
STDLIB = Path("/usr/lib/python3.12")
LIBDIR = Path("/usr/lib/x86_64-linux-gnu")
DYNLOAD = "python3.12/lib-dynload"
PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]+(?::amd64)?")
STDLIB_PACKAGES = ("libpython3.12-minimal:amd64", "libpython3.12-stdlib:amd64")
APT_UPDATE_STAMP = Path("/var/lib/apt/periodic/update-success-stamp")
APT_MAX_AGE = 48 * 60 * 60


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def query(*args):
    return subprocess.check_output(
        args, text=True, env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"}
    )


def package_owners(paths):
    """Query the canonical paths in one batch, including architecture qualifiers."""
    owners = {}
    for line in query("dpkg-query", "-S", *sorted(paths)).splitlines():
        package, _, name = line.partition(": ")
        if name in owners or not PACKAGE.fullmatch(package):
            raise ValueError(f"Unklare Paketzuordnung für {line}")
        owners[name] = package
    if owners.keys() != set(paths):
        raise ValueError("Unvollständige Paketzuordnung")
    return owners


def installed(packages):
    fmt = r"${binary:Package} ${Architecture} ${Version} ${db:Status-Status}\n"
    lines = query("dpkg-query", "-W", "-f=" + fmt, *sorted(packages))
    versions = {}
    for line in lines.splitlines():
        name, arch, version, status = line.split()
        if status != "installed" or arch not in {"amd64", "all"} or name in versions:
            raise ValueError(f"Unzulässiger Paketstand für {name}")
        versions[name] = {"architecture": arch, "version": version}
    if versions.keys() != set(packages):
        raise ValueError("Fehlendes Debian-Paket")
    return versions


def runtime_path(name):
    relative = Path(name)
    if ".." in relative.parts or relative.is_absolute():
        raise ValueError(f"Ungültiger Bibliothekspfad {name}")
    if relative.parent == Path(DYNLOAD):
        return STDLIB / "lib-dynload" / relative.name
    if relative.parent != Path("."):
        raise ValueError(f"Unbekannte Bibliothek {name}")
    return LIBDIR / relative.name


def standard_library_sources():
    """Cover Debian's Python sources, including modules frozen inside the launcher."""
    sources = set()
    for name in query("dpkg-query", "-L", *STDLIB_PACKAGES).splitlines():
        path = Path(name)
        if path.suffix == ".py" and path.is_relative_to(STDLIB):
            sources.add(path.relative_to(STDLIB).as_posix())
    if not sources:
        raise ValueError("Keine Python-Standardbibliothek in der Paketdatenbank")
    return sources


def build_host(libraries, modules):
    import ensurepip

    if Path(sys.executable).resolve() != Path("/usr/bin/python3.12"):
        raise ValueError("System-Python 3.12 erforderlich")
    # Ubuntu seeds venv from python3-pip-whl rather than a vendored wheel.
    seed = ensurepip._get_packages()["pip"]
    if not seed.wheel_path:
        raise ValueError("Keine systemweite pip-Startdatei")
    paths = {name: runtime_path(name) for name in libraries}
    paths.update(
        {
            "python": Path(sys.executable),
            "ensurepip": Path(ensurepip.__file__),
            "pip-seed": Path(seed.wheel_path),
            "git": Path("/usr/bin/git"),
            "dpkg": Path("/usr/bin/dpkg"),
            "dpkg-deb": Path("/usr/bin/dpkg-deb"),
        }
    )
    for name in modules:
        if not re.fullmatch(r"(?:\w+/)*[\w-]+\.py", name):
            raise ValueError(f"Ungültiger Modulname {name}")
        paths["stdlib/" + name] = STDLIB / name
    resolved = {name: str(p.resolve(strict=True)) for name, p in paths.items()}
    owners = package_owners(set(resolved.values()))
    files = {
        name: {"source": path, "package": owners[path], "sha256": sha(Path(path))}
        for name, path in resolved.items()
    }
    return {
        "system": platform.freedesktop_os_release()["PRETTY_NAME"],
        "python": platform.python_version(),
        "pip": seed.version,
        "packages": installed(set(owners.values())),
        "files": files,
    }


def native_files(internal):
    if (
        any(p.is_symlink() for p in (internal, internal.parent, internal.parent.parent))
        or not internal.is_dir()
    ):
        raise ValueError("Reader-Laufzeit fehlt oder ist verlinkt")
    result = {}
    for path in internal.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f"Unzulässige Reader-Datei {path}")
        if path.is_file():
            with path.open("rb") as stream:
                elf = stream.read(4) == b"\x7fELF"
            if elf or ".so" in path.name or path == internal / "base_library.zip":
                result[path.relative_to(internal).as_posix()] = sha(path)
    return result


def wheel_files(wheels, files, lock, *, root=None):
    expected = {Path(name).name: name for name in files}
    if len(expected) != len(files):
        raise ValueError("Mehrdeutige Bibliotheksnamen")
    found = {}
    for row in ((root or ROOT) / WHEEL_PINS).read_text().splitlines():
        digest, filename = row.split()
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or not re.fullmatch(
            r"[a-zA-Z0-9_.+\-]+\.whl", filename
        ):
            raise ValueError(f"Ungültiger Wheel-Pin: {filename}")
        wheel = wheels / filename
        if wheel.is_symlink() or sha(wheel) != digest:
            raise ValueError(f"Ungültiges Wheel {filename}")
        distribution, version, _ = filename.split("-", 2)
        if f"{distribution}=={version}".lower() not in lock:
            continue
        with zipfile.ZipFile(wheel) as archive:
            for entry in archive.infolist():
                key = expected.get(Path(entry.filename).name)
                if key is None:
                    continue
                with archive.open(entry) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != files[key]:
                        continue
                if key in found:
                    raise ValueError(f"Mehrdeutige Herkunft für {key}")
                found[key] = {"wheel": filename, "member": entry.filename}
    return found


def reader_revision(version, commit):
    """The commit identifies sources, only the counter determines upgrade order."""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Ungültiger Reader-Commit")
    if re.fullmatch(r"0\.1\.0~dev0\+git\.[0-9]{8}\." + commit[:7] + r"\+qt1", version):
        return 0
    match = re.fullmatch(
        r"0\.1\.0~dev0\+reader\.([1-9][0-9]*)\.g" + commit[:7], version
    )
    if not match:
        raise ValueError("Reader-Version passt nicht zum Commit oder Bauzähler")
    return int(match[1])


def pinned_reader(root=None):
    root = root or ROOT
    reader = json.loads((root / "packaging/component-sources.json").read_text())[READER]
    pins = (root / "packaging/release-assets.sha256").read_text().splitlines()
    matches = [
        row.split("  ")[1]
        for row in pins
        if row.startswith(reader["sha256"] + "  dist/")
        and row.endswith("/linux-command-reader-amd64.deb")
        and "/standalone-system/" not in row
    ]
    if len(matches) != 1:
        raise ValueError("Kein eindeutiger Reader-Pin")
    reader_revision(reader["version"], reader["commit"])
    return reader, root / matches[0]


def inventory(wheels, repository, *, root=None):
    """Write a review candidate to stdout. Never update pins automatically."""
    reader, source = pinned_reader(root)
    requirements = query(
        "git",
        "-C",
        repository,
        "--no-replace-objects",
        "show",
        reader["commit"] + ":requirements-dev.lock",
    )
    lock = {
        row.lower().replace("-", "_")
        for row in requirements.splitlines()
        if "==" in row
    }
    with tempfile.TemporaryDirectory() as work:
        deb = Path(work) / "reader.deb"
        shutil.copyfile(source, deb)
        if sha(deb) != reader["sha256"]:
            raise ValueError("Reader-DEB weicht vom Pin ab")
        identity = query(
            "dpkg-deb", "-f", deb, "Package", "Architecture", "Version"
        ).splitlines()
        if identity != [
            f"Package: {READER}",
            "Architecture: amd64",
            f"Version: {reader['version']}",
        ]:
            raise ValueError("Reader-Paketidentität stimmt nicht")
        tree = Path(work) / "tree"
        subprocess.run(["dpkg-deb", "-x", deb, tree], check=True)
        internal = tree / "opt" / READER / "_internal"
        files = native_files(internal)
        with zipfile.ZipFile(internal / "base_library.zip") as archive:
            modules = {name.removesuffix("c") for name in archive.namelist()}
        modules.update(standard_library_sources())
        from_wheels = wheel_files(wheels, files, lock, root=root)
        libraries = sorted(files.keys() - from_wheels.keys() - {"base_library.zip"})
        host = build_host(libraries, sorted(modules))
        for name in libraries:
            if host["files"][name]["sha256"] != files[name]:
                raise ValueError(f"Abweichende Systembibliothek {name}")
        return {
            "reader_sha256": reader["sha256"],
            "reader_commit": reader["commit"],
            "reader_version": reader["version"],
            "wheels_sha256": sha((root or ROOT) / WHEEL_PINS),
            "host": host,
            "wheels": from_wheels,
            "runtime": files,
        }


def load_inventory(*, root=None):
    reader, _ = pinned_reader(root)
    path = (root or ROOT) / MANIFEST
    raw = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(raw).hexdigest() != reader.get(
        "runtime_sha256"
    ):
        raise ValueError("Reader-Herkunftsnachweis fehlt oder weicht vom Pin ab")
    data = json.loads(raw)
    if (
        data["reader_sha256"] != reader["sha256"]
        or data["reader_commit"] != reader["commit"]
        or data["reader_version"] != reader["version"]
        or data["wheels_sha256"] != sha((root or ROOT) / WHEEL_PINS)
    ):
        raise ValueError("Reader oder Wheels passen nicht zum Herkunftsnachweis")
    host = data["host"]
    if {entry["package"] for entry in host["files"].values()} != host[
        "packages"
    ].keys():
        raise ValueError("Paketliste stimmt nicht mit den Hostdateien überein")
    for name in data["runtime"].keys() - data["wheels"].keys() - {"base_library.zip"}:
        if data["runtime"][name] != host["files"][name]["sha256"]:
            raise ValueError(f"Unpassender Hostnachweis für {name}")
    return data


def check_payload(internal, data):
    if native_files(internal) != data["runtime"]:
        raise ValueError("Reader-Laufzeit weicht vom Herkunftsnachweis ab")


def check_host(data):
    files = data["host"]["files"]
    modules = [
        name.removeprefix("stdlib/") for name in files if name.startswith("stdlib/")
    ]
    libraries = data["runtime"].keys() - data["wheels"].keys() - {"base_library.zip"}
    actual = build_host(libraries, modules)
    expected = data["host"]
    if actual != expected:
        changes = [
            name
            for key in ("packages", "files")
            for name in actual[key].keys() | expected[key].keys()
            if actual[key].get(name) != expected[key].get(name)
        ]
        raise ValueError(
            "Reader-Bauhost weicht ab. Neubau prüfen. "
            + ", ".join(sorted(changes)[:10])
        )


def check_updates(data):
    """Check all versions in local APT indexes, including phased updates."""
    packages = data["host"]["packages"]
    if not packages or not all(PACKAGE.fullmatch(name) for name in packages):
        raise ValueError("Ungültige Reader-Paketliste")
    available = {name.split(":")[0]: set() for name in packages}
    for line in query("apt-cache", "madison", *sorted(packages)).splitlines():
        name, version, _ = map(str.strip, line.split("|", 2))
        if name in available:
            available[name].add(version)
    alerts = []
    for package, record in packages.items():
        versions = available[package.split(":")[0]]
        current = record["version"]
        if current not in versions:
            alerts.append(f"{package} {current} fehlt im lokalen APT-Index")
        for version in sorted(versions - {current}):
            rc = subprocess.run(
                ["dpkg", "--compare-versions", version, "gt", current]
            ).returncode
            if rc == 0:
                alerts.append(f"{package} {current} → {version}")
            elif rc != 1:
                raise ValueError(f"Fehler beim Versionsvergleich für {package}")
    if alerts:
        raise ValueError("Reader-Neubau prüfen. " + ", ".join(alerts))


def check_apt_freshness():
    try:
        age = time.time() - APT_UPDATE_STAMP.stat().st_mtime
    except FileNotFoundError as exc:
        raise ValueError("Letzter erfolgreicher APT-Listenabruf unbelegt.") from exc
    if not 0 <= age <= APT_MAX_AGE:
        raise ValueError("APT-Listenabruf älter als 48 Stunden oder Uhrzeit ungültig.")


def check_maintenance(data):
    failed = False
    for label, check, args in (
        ("APT-Listenalter", check_apt_freshness, ()),
        ("APT-Paketstände", check_updates, (data,)),
        ("Reader-Bauhost", check_host, (data,)),
    ):
        try:
            check(*args)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"{label}: {exc}", file=sys.stderr)
            failed = True
        else:
            print(f"{label}: OK")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--inventory", type=Path, nargs=2, metavar=("WHEEL_DIR", "READER_REPO")
    )
    group.add_argument("--check-host", action="store_true")
    group.add_argument("--check-updates", action="store_true")
    group.add_argument("--check-maintenance", action="store_true")
    args = parser.parse_args()
    if args.inventory:
        print(json.dumps(inventory(*args.inventory), sort_keys=True, indent=2))
    elif args.check_host:
        check_host(load_inventory())
        print("Reader-Bauhost entspricht dem Herkunftsnachweis.")
    elif args.check_maintenance:
        return check_maintenance(load_inventory())
    else:
        check_updates(load_inventory())
        print("Kein neuerer Paketstand im lokalen APT-Index gefunden.")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Reader: {exc}")
