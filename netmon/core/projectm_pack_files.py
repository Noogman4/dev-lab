"""Bounded file inventory and content comparison for projectM preset imports."""

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat

from netmon.core import projectm_archive, projectm_zip
from netmon.core.archive_limits import ByteBudget, copy_limited
from netmon.core.projectm_import_plan import MAX_OUTPUT_DIRECTORIES
from netmon.core.user_files import _open_source


@dataclass(frozen=True)
class FolderFile:
    path: Path
    file_size: int


def folder_members(folder):
    allowed = projectm_zip.PRESET_EXTENSIONS | projectm_zip.ASSET_EXTENSIONS
    entries = []
    seen = 0
    directories = 0
    total = ByteBudget(projectm_archive.MAX_TOTAL_BYTES)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Preset source must be a regular directory.")
    for root, subdirs, names, descriptor in os.fwalk(folder):
        relative = Path(root).relative_to(folder)
        subdirs.sort()
        names.sort()
        seen += len(subdirs) + len(names)
        directories += len(subdirs)
        if seen > projectm_archive.MAX_MEMBERS:
            raise ValueError("Preset folder has too many entries.")
        if directories > MAX_OUTPUT_DIRECTORIES or len(relative.parts) > 31:
            raise ValueError("Preset folder exceeds the directory or depth limit.")
        for name in subdirs:
            if not stat.S_ISDIR(
                os.stat(name, dir_fd=descriptor, follow_symlinks=False).st_mode
            ):
                raise ValueError("Preset source contains a directory link.")
        for name in names:
            if Path(name).suffix.lower() not in allowed:
                continue
            info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or info.st_size > projectm_archive.MAX_FILE_BYTES
            ):
                raise ValueError("Preset source contains an unsafe or oversized file.")
            total.consume(info.st_size)
            entries.append(
                (FolderFile(Path(root) / name, info.st_size), (*relative.parts, name))
            )
    return entries


def copy_folder_member(member, destination, budget):
    with os.fdopen(_open_source(member.path), "rb") as source:
        before = os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("Preset file is no longer a single regular file.")
        count = copy_limited(
            source,
            destination,
            min(projectm_archive.MAX_FILE_BYTES, member.file_size),
            expected_size=member.file_size,
            budget=budget,
        )
        after = os.fstat(source.fileno())
        if (before.st_mtime_ns, before.st_ctime_ns) != (
            after.st_mtime_ns,
            after.st_ctime_ns,
        ):
            raise ValueError("Preset file changed during import.")
        return count


class DigestWriter:
    def __init__(self, destination=None):
        self.digest = hashlib.sha256()
        self.destination = destination

    def write(self, payload):
        size = (
            len(payload)
            if self.destination is None
            else self.destination.write(payload)
        )
        if size:
            self.digest.update(payload[:size])
        return size


def canonical_manifest(records):
    """Ignore outer folder wrappers while preserving paths inside a pack."""
    if not records:
        return records
    first = next(iter(records))
    strip = 0
    while all(
        len(parts) > strip + 1 and parts[strip] == first[strip] for parts in records
    ):
        strip += 1
    return {parts[strip:]: value for parts, value in records.items()}


def manifest(entries, copy_member, budget):
    result = {}
    for member, parts in entries:
        writer = DigestWriter()
        size = copy_member(member, writer, budget)
        result[parts] = (size, writer.digest.hexdigest())
    return result


def existing_match(root, packs, pack_name, requested, incoming):
    """Find an installed copy and describe any changes to a same-named pack."""
    canonical = canonical_manifest(incoming)
    incoming_sizes = {name: entry[0] for name, entry in canonical.items()}
    compare_budget = ByteBudget(3 * projectm_archive.MAX_TOTAL_BYTES)
    previous = None
    with os.scandir(packs) as children:
        for index, child in enumerate(children, start=1):
            if index > projectm_archive.MAX_MEMBERS:
                raise ValueError("Too many existing preset pack entries.")
            if not child.is_dir(follow_symlinks=False):
                continue
            try:
                entries = folder_members(Path(child.path))
            except ValueError:
                if child.name == pack_name:
                    raise
                continue
            sizes = canonical_manifest(
                {parts: member.file_size for member, parts in entries}
            )
            if child.name != pack_name and incoming_sizes != sizes:
                continue
            installed = manifest(entries, copy_folder_member, compare_budget)
            if canonical_manifest(installed) == canonical:
                return child.path, None
            if child.name == pack_name:
                previous = installed

    # Older folder imports could place these same files directly in Presets.
    # Check only the requested paths there, without scanning unrelated files.
    loose = []
    for member, parts in requested:
        if parts[0] in {packs.name, ".netmon_projectm_flat_scan_v1"}:
            break
        path = root.joinpath(*parts)
        try:
            info = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            break
        if not stat.S_ISREG(info.st_mode) or info.st_size != member.file_size:
            break
        loose.append((FolderFile(path, info.st_size), parts))
    else:
        if manifest(loose, copy_folder_member, compare_budget) == incoming:
            return str(root), None
    return None, previous
