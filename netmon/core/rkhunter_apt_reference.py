"""Refresh verified rkhunter file records from the current APT transaction."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

DATABASE = Path("/var/lib/rkhunter/db/rkhunter.dat")
CACHE = Path("/var/cache/apt/archives")
STATE = Path("/run/netmon-rkhunter-apt")
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}
FILE = re.compile(r"/usr/(?:bin|sbin|lib(?:/[a-zA-Z0-9_+.-]+)*)/[a-zA-Z0-9_+.-]+")
PAYLOAD = re.compile(r"/(?:usr/)?(?:bin|sbin|lib)(?:/[a-zA-Z0-9_+.-]+)+")
IDENTITY = re.compile(r"[a-z0-9][a-z0-9+.-]*:[a-z0-9][a-z0-9-]*")
SHA256 = re.compile(r"[0-9a-f]{64}")


def run(*args, timeout=30):
    return subprocess.check_output(args, env=ENV, text=True, timeout=timeout)


def protected(path, kind):
    info = path.lstat()
    if not kind(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError(f"Unprotected path: {path}")
    if kind is stat.S_ISREG and info.st_nlink != 1:
        raise ValueError(f"Unexpected link count: {path}")
    return info


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def database_bytes():
    for directory in reversed(DATABASE.parents):
        protected(directory, stat.S_ISDIR)
    info = protected(DATABASE, stat.S_ISREG)
    if info.st_size > 2**20:
        raise ValueError("rkhunter database is too large")
    return DATABASE.read_bytes()


def tracked_files(data):
    lines = data.decode().splitlines()
    headers = set(lines)
    if not {"FormatVersion:1", "Attributes:Stored"} <= headers or not headers & {
        "Hash:SHA256",
        "Hash:/usr/bin/sha256sum",
        "Hash:/bin/sha256sum",
    }:
        raise ValueError("rkhunter reference format or hash mode is unsupported")

    records = {}
    for line in lines:
        fields = line.split(":")
        if len(fields) != 14 or fields[:2] != ["File", "0"] or fields[-1]:
            continue
        _, _, path, checksum, inode, mode, uid, gid, size, mtime, _, links, link, _ = (
            fields
        )
        if (
            not FILE.fullmatch(path)
            or not SHA256.fullmatch(checksum)
            or links != "0"
            or link
            or any(not part.isdigit() for part in (inode, uid, gid, size, mtime))
            or not re.fullmatch(r"[0-7]{3,4}", mode)
        ):
            continue
        if path in records:
            raise ValueError(f"Duplicate rkhunter reference: {path}")
        records[path] = (
            checksum,
            int(mode, 8),
            int(uid),
            int(gid),
            int(size),
            int(inode),
            int(mtime),
        )
    return records


def live_record(path):
    file = Path(path)
    try:
        if file.resolve(strict=True) != file:
            return None
        for parent in reversed(file.parents):
            protected(parent, stat.S_ISDIR)
        info = protected(file, stat.S_ISREG)
        return (
            digest(file),
            stat.S_IMODE(info.st_mode),
            info.st_uid,
            info.st_gid,
            info.st_size,
            info.st_ino,
            int(info.st_mtime),
        )
    except (OSError, ValueError):
        return None


def archive_records(archive, wanted):
    records = {}
    with tempfile.TemporaryFile() as contents:
        subprocess.run(
            ("/usr/bin/dpkg-deb", "--fsys-tarfile", str(archive)),
            env=ENV,
            stdout=contents,
            timeout=90,
            check=True,
        )
        contents.seek(0)
        with tarfile.open(fileobj=contents, mode="r|") as members:
            for member in members:
                path = "/" + member.name.removeprefix("./")
                if not PAYLOAD.fullmatch(path) or any(
                    part in {".", ".."} for part in path.split("/")
                ):
                    continue
                if not path.startswith("/usr/"):
                    path = "/usr" + path
                if path not in wanted:
                    continue
                if path in records:
                    raise ValueError(f"Duplicate archive member: {path}")
                if not member.isfile() or member.uid != 0 or member.mode & 0o022:
                    continue
                with members.extractfile(member) as handle:
                    checksum = hashlib.file_digest(handle, "sha256").hexdigest()
                records[path] = (
                    checksum,
                    member.mode,
                    member.uid,
                    member.gid,
                    member.size,
                    int(member.mtime),
                )
    return records


def expected_changes(archives, baseline):
    import apt_pkg

    apt_pkg.init()
    apt_pkg.config.set("Dir::Cache::pkgcache", "")
    apt_pkg.config.set("Dir::Cache::srcpkgcache", "")
    cache = apt_pkg.Cache(None)
    sources = apt_pkg.SourceList()
    sources.read_main_list()
    records = apt_pkg.PackageRecords(cache)
    clean = {path for path, stored in baseline.items() if live_record(path) == stored}
    if not clean:
        return {}
    cached_paths = {
        name: path for path in clean for name in (path, path.removeprefix("/usr"))
    }
    changes = {}
    ambiguous = set()

    for archive in archives:
        package, architecture, version = run(
            "/usr/bin/dpkg-deb",
            "--show",
            "--showformat=${Package}\n${Architecture}\n${Version}\n",
            str(archive),
        ).splitlines()
        identity = f"{package}:{architecture}"
        if not IDENTITY.fullmatch(identity) or identity not in cache:
            continue
        installed = cache[identity].current_ver
        if (
            installed is None
            or apt_pkg.version_compare(version, installed.ver_str) <= 0
        ):
            continue
        package_files = run("/usr/bin/dpkg-query", "--listfiles", identity).splitlines()
        wanted = {cached_paths[path] for path in package_files if path in cached_paths}
        if not wanted:
            continue
        for upgrade in cache[identity].version_list:
            if upgrade.ver_str != version or upgrade.arch != architecture:
                continue
            archive_hash = digest(archive)
            trusted = False
            for entry in upgrade.file_list:
                index = sources.find_index(entry[0])
                if index and index.is_trusted and records.lookup(entry):
                    if records.sha256_hash == archive_hash:
                        trusted = True
                        break
            if not trusted:
                continue

            for path, expected in archive_records(archive, wanted).items():
                if path in changes:
                    ambiguous.add(path)
                changes[path] = [identity, version, expected]

    return {path: value for path, value in changes.items() if path not in ambiguous}


def changed_and_installed(changes, baseline):
    versions = {}
    verified = {}
    for path, (identity, version, expected) in changes.items():
        if identity not in versions:
            versions[identity] = run(
                "/usr/bin/dpkg-query",
                "--show",
                "--showformat=${db:Status-Status}\n${Version}",
                identity,
            )
        if versions[identity] != f"installed\n{version}":
            continue
        current = live_record(path)
        if (
            current
            and current != baseline[path]
            and (*current[:5], current[6]) == tuple(expected)
        ):
            verified[path] = current
    return verified


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def refresh_files(original, verified):
    # Run the vendor command on a private copy. Publish only the selected entries.
    with tempfile.TemporaryDirectory(
        prefix="netmon-propupd-", dir=DATABASE.parent
    ) as folder:
        stage = Path(folder)
        (stage / "rkhunter.dat").write_bytes(original)
        shutil.copytree(DATABASE.parent / "i18n", stage / "i18n")
        run(
            "/usr/bin/rkhunter",
            "--dbdir",
            str(stage),
            "--tmpdir",
            str(stage),
            "--nolog",
            "--nomow",
            "--propupd",
            ",".join(sorted(verified)),
            timeout=120,
        )
        refreshed = (stage / "rkhunter.dat").read_bytes()
    refreshed_records = tracked_files(refreshed)
    if any(refreshed_records.get(path) != record for path, record in verified.items()):
        raise ValueError("rkhunter output does not match the verified files")

    replacements = {
        line.split(b":", 3)[2].decode(): line
        for line in refreshed.splitlines(keepends=True)
        if line.startswith(b"File:0:")
    }
    updated = []
    for line in original.splitlines(keepends=True):
        key = line.split(b":", 3)[2].decode() if line.startswith(b"File:0:") else ""
        updated.append(replacements[key] if key in verified else line)
    if database_bytes() != original:
        raise ValueError("rkhunter reference changed during this APT transaction")
    if any(live_record(path) != record for path, record in verified.items()):
        raise ValueError("A verified file changed during the reference update")
    backup = DATABASE.with_name("rkhunter.dat.netmon-apt.bak")
    atomic_write(backup, original)
    atomic_write(DATABASE, b"".join(updated))
    print(f"NetMon rkhunter: updated {len(verified)} verified file record(s).")


def transaction_id():
    """Identify APT even when its post hook runs below a forked copy of APT."""
    pid = os.getppid()
    process = Path(f"/proc/{pid}")
    identity = (os.readlink(process / "exe"), (process / "cmdline").read_bytes())
    while True:
        fields = (process / "stat").read_text().rsplit(")", 1)[1].split()
        parent = int(fields[1])
        if parent <= 1:
            break
        ancestor = Path(f"/proc/{parent}")
        try:
            command = (
                os.readlink(ancestor / "exe"),
                (ancestor / "cmdline").read_bytes(),
            )
        except OSError:
            break
        if command != identity:
            break
        pid, process = parent, ancestor
    return f"{pid}-{fields[19]}"


def main(action):
    if os.getuid() != 0 or os.geteuid() != 0 or not DATABASE.exists():
        return
    if action not in {"prepare", "apply"}:
        raise ValueError("Unknown APT hook action")
    STATE.mkdir(mode=0o700, exist_ok=True)
    if stat.S_IMODE(protected(STATE, stat.S_ISDIR).st_mode) != 0o700:
        raise ValueError("APT reference state is not private")
    transaction = STATE / f"{transaction_id()}.json"

    if action == "prepare":
        transaction.unlink(missing_ok=True)
        candidates = sys.stdin.read(2**20 + 1)
        if len(candidates) > 2**20:
            raise ValueError("APT package input is too large")
        for directory in (*reversed(CACHE.parents), CACHE):
            protected(directory, stat.S_ISDIR)
        archives = []
        for item in dict.fromkeys(candidates.splitlines()):
            archive = Path(item)
            if (
                archive.parent == CACHE
                and archive.suffix == ".deb"
                and archive.is_file()
            ):
                protected(archive, stat.S_ISREG)
                archives.append(archive)
        if archives:
            original = database_bytes()
            changes = expected_changes(archives, tracked_files(original))
            if changes:
                atomic_write(
                    transaction,
                    json.dumps(
                        [hashlib.sha256(original).hexdigest(), changes]
                    ).encode(),
                )
    elif transaction.is_file():
        reference, changes = json.loads(transaction.read_bytes())
        transaction.unlink()
        original = database_bytes()
        if hashlib.sha256(original).hexdigest() != reference:
            raise ValueError("rkhunter reference changed during this APT transaction")
        verified = changed_and_installed(changes, tracked_files(original))
        if verified:
            refresh_files(original, verified)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as exc:
        # A reference check must not make APT abort an unrelated package upgrade.
        print(f"NetMon rkhunter: reference update skipped ({exc}).", file=sys.stderr)
