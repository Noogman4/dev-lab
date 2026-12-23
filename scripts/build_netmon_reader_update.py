#!/usr/bin/env python3
"""Build a private Reader security update proposal from reviewed sources and wheels."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_netmon_standalone_download_debs as standalone
import netmon_reader_runtime as runtime
from netmon_qt_runtime import check_qt_deb
from netmon_reader_runtime import READER, query, sha

ROOT = Path(__file__).resolve().parents[1]
SOURCES = "packaging/component-sources.json"
ASSETS = "packaging/release-assets.sha256"
DOWNLOADS = "packaging/standalone-downloads.sha256"
FILENAME, _, *LAYOUT = next(row for row in standalone.PACKAGES if row[1] == READER)
SUFFIX = standalone.STANDALONE_SUFFIX


def require_upgrade(version, previous):
    if subprocess.run(
        ["/usr/bin/dpkg", "--compare-versions", version, "gt", previous]
    ).returncode:
        raise ValueError(f"Kein Upgrade von {previous} auf {version}")


def next_version(previous, commit, revision):
    if revision <= runtime.reader_revision(previous, commit):
        raise ValueError("Der Bauzähler muss steigen")
    version = f"0.1.0~dev0+reader.{revision}.g{commit[:7]}"
    for suffix in ("", SUFFIX):
        require_upgrade(version + suffix, previous + suffix)
    return version


def check_transition(old, new):
    """Allow upgraded packages, never silently bless modified same-version files."""
    for name, before in old["packages"].items():
        after = new["packages"].get(name)
        if not after or before["architecture"] != after["architecture"]:
            raise ValueError(f"Paket oder Architektur fehlt: {name}")
        if before != after:
            require_upgrade(after["version"], before["version"])
    for name, before in old["files"].items():
        package = before["package"]
        after = new["files"].get(name)
        if not after or after["package"] != package:
            raise ValueError(f"Geänderte Paketzuordnung: {name}")
        if before != after and old["packages"][package] == new["packages"][package]:
            raise ValueError(f"Datei ohne Paketupdate verändert: {name}")


def changes(old, new):
    return {
        key: {"before": old.get(key), "after": new.get(key)}
        for key in sorted(old.keys() | new.keys())
        if old.get(key) != new.get(key)
    }


def package_files(deb):
    """Compare control files, installed bytes, symlink targets and permissions."""
    entries = {}
    for flag, prefix in (("--ctrl-tarfile", "DEBIAN/"), ("--fsys-tarfile", "")):
        with subprocess.Popen(["dpkg-deb", flag, deb], stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
                for member in archive:
                    name = prefix + member.name.removeprefix("./")
                    if name in entries:
                        raise ValueError(f"Doppelter Paketpfad: {name}")
                    entry = dict(
                        kind=member.type.decode("ascii"),
                        mode=oct(member.mode),
                        uid=member.uid,
                        gid=member.gid,
                    )
                    if member.isfile():
                        with archive.extractfile(member) as stream:
                            entry["sha256"] = hashlib.file_digest(
                                stream, "sha256"
                            ).hexdigest()
                    elif member.issym() or member.islnk():
                        entry["target"] = member.linkname
                    elif not member.isdir():
                        raise ValueError(f"Unbekannter Dateityp: {name}")
                    entries[name] = entry
            while proc.stdout.read(65536):
                pass
            if proc.wait():
                raise ValueError(f"Fehler beim Paketvergleich: {deb.name}")
    return entries


def write_json(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def replace_pin(path, name, old, new):
    lines = path.read_text().splitlines()
    matches = [i for i, line in enumerate(lines) if line.split()[1:] == [str(name)]]
    if len(matches) != 1 or lines[matches[0]] != f"{old}  {name}":
        raise ValueError(f"Fehlender oder widersprüchlicher Pin: {name}")
    lines[matches[0]] = f"{new}  {name}"
    path.write_text("\n".join(lines) + "\n")


def update_pages(tree, previous, version, deb):
    for language in ("", "en"):
        for filename in ("download1.html", "downloads.html"):
            relative = Path("site") / language / filename
            html = (ROOT / relative).read_text()
            label = f"Standalone · {previous}{SUFFIX}</p>"
            if html.count(label) != 1:
                raise ValueError(f"Reader-Beschriftung unklar: {relative}")
            start, rest = html.split(label)
            card, end = rest.split("</small>", 1)
            prefix, size = card.rsplit("<small>Linux · amd64 · ", 1)
            if "id=linux-command-reader&amp;" not in prefix or not size.endswith(" MB"):
                raise ValueError(f"Reader-Größe unklar: {relative}")
            path = tree / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"{start}Standalone · {version}{SUFFIX}</p>{prefix}"
                f"<small>Linux · amd64 · {round(deb.stat().st_size/1_000_000)} MB</small>{end}"
            )


def check_version(deb, expected):
    if query("dpkg-deb", "-f", deb, "Version").strip() != expected:
        raise ValueError(f"Falsche Version in {deb.name}")


def build(repository, wheels, output, revision):
    if os.path.lexists(output):
        raise FileExistsError(output)
    old = runtime.load_inventory()
    # Only the host may change. The reviewed source and wheel inputs stay fixed.
    metadata = [
        SOURCES,
        ASSETS,
        DOWNLOADS,
        runtime.MANIFEST,
        "packaging/component-wheels.sha256",
    ]
    baseline = {name: sha(ROOT / name) for name in metadata}
    reader, source = runtime.pinned_reader()
    commit, previous = reader["commit"], reader["version"]
    version = next_version(previous, commit, revision)
    if (
        query(
            "git",
            "-C",
            repository,
            "--no-replace-objects",
            "rev-parse",
            f"refs/tags/{reader['tag']}^{{commit}}",
        ).strip()
        != commit
    ):
        raise ValueError("Reader-Tag passt nicht zum Commit")
    raw = Path(standalone.COMPONENT_DIR) / FILENAME
    if ROOT / raw != source:
        raise ValueError("Reader-Pfad stimmt nicht mit dem Suite-Bau überein")
    [(old_download, relative)] = [
        line.split()
        for line in (ROOT / ASSETS).read_text().splitlines()
        if line.endswith("/" + FILENAME) and "  dist/standalone-system/" in line
    ]
    download = Path(relative)
    if download != Path(standalone.DOWNLOAD_DIR) / FILENAME:
        raise ValueError("Ungültiger Downloadpfad")
    with TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        tree = work / "proposal"
        (tree / "packaging").mkdir(parents=True)
        for pin in (ASSETS, DOWNLOADS):
            shutil.copyfile(ROOT / pin, tree / pin)
        inputs = {}
        for path, digest, suffix in (
            (raw, reader["sha256"], ""),
            (download, old_download, SUFFIX),
        ):
            reference = work / ("previous" + suffix + ".deb")
            shutil.copyfile(ROOT / path, reference)
            if sha(reference) != digest:
                raise ValueError(f"Bisheriges Paket weicht vom Pin ab: {path}")
            check_version(reference, previous + suffix)
            inputs[path] = reference
            (tree / path).parent.mkdir(parents=True)
        replace_pin(tree / DOWNLOADS, FILENAME, old_download, old_download)
        subprocess.run(
            [
                "/bin/bash",
                "--noprofile",
                "--norc",
                "-euc",
                """
            set -o pipefail
            umask 022
            source "$root/scripts/netmon_component_build.sh"
            prepare_component_build
            build_reader_input
            """,
            ],
            env=dict(
                PATH="/usr/bin:/bin",
                LANG="C.UTF-8",
                root=str(ROOT),
                work=str(work),
                reader=str(repository),
                wheels=str(wheels),
                reader_commit=commit,
                reader_version=version,
            ),
            check=True,
        )
        (work / FILENAME).rename(tree / raw)
        sources = json.loads((ROOT / SOURCES).read_text())
        if sources[READER] != reader:
            raise ValueError("Reader-Pins während des Baus geändert")
        candidate = sources[READER]
        candidate.update(version=version, sha256=sha(tree / raw))
        replace_pin(tree / ASSETS, raw, reader["sha256"], candidate["sha256"])
        write_json(tree / SOURCES, sources)
        inventory = runtime.inventory(work / "wheels", repository, root=tree)
        write_json(tree / runtime.MANIFEST, inventory)
        candidate["runtime_sha256"] = sha(tree / runtime.MANIFEST)
        write_json(tree / SOURCES, sources)
        verified = runtime.load_inventory(root=tree)
        check_transition(old["host"], verified["host"])
        runtime.check_host(verified)
        runtime.check_updates(verified)
        check_qt_deb(tree / raw, READER, reader_inventory=verified)
        standalone.build_package(tree / raw, tree / download, READER, LAYOUT, verified)
        check_version(tree / download, version + SUFFIX)
        digest = sha(tree / download)
        replace_pin(tree / ASSETS, download, old_download, digest)
        replace_pin(tree / DOWNLOADS, FILENAME, old_download, digest)
        update_pages(tree, previous, version, tree / download)
        report = {
            "previous": previous,
            "version": version,
            "packages": changes(old["host"]["packages"], verified["host"]["packages"]),
            "host_files": changes(old["host"]["files"], verified["host"]["files"]),
            "runtime": changes(old["runtime"], verified["runtime"]),
            "debs": {
                str(path): {
                    "before": sha(reference),
                    "after": sha(tree / path),
                    "changes": changes(
                        package_files(reference), package_files(tree / path)
                    ),
                }
                for path, reference in inputs.items()
            },
        }
        write_json(work / "changes.json", report)
        (work / "SHA256SUMS").write_text(
            "".join(
                f"{sha(path)}  {path.relative_to(work)}\n"
                for path in [work / "changes.json", *sorted(tree.rglob("*"))]
                if path.is_file()
            )
        )
        if any(sha(ROOT / name) != digest for name, digest in baseline.items()):
            raise ValueError("Eingaben während des Baus geändert")
        output.mkdir(mode=0o700)
        for name in ("proposal", "changes.json", "SHA256SUMS"):
            (work / name).rename(output / name)
        print(
            f"Prüfvorschlag {version} in {output}. Geänderte Laufzeitdateien: {len(report['runtime'])}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("wheels", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", type=int, required=True)
    args = parser.parse_args()
    os.environ["PATH"] = "/usr/bin:/bin"
    os.umask(0o022)
    try:
        build(
            args.repository.resolve(strict=True),
            args.wheels.resolve(strict=True),
            args.output.absolute(),
            args.revision,
        )
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Reader-Update: {exc}")
