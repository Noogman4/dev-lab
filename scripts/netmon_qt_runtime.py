"""Check the bundled Qt runtime without importing code from a DEB."""

from email.parser import BytesHeaderParser
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

BROWSER = "netmon-secure-browser"
READER = "netmon-linux-reader"
RUNTIMES = {
    BROWSER: ("usr/lib/netmon-secure-browser", (6, 11, 3)),
    READER: ("opt/netmon-linux-reader", (6, 12, 1)),
}
QT_BUILD = re.compile(rb"\x00Qt ([0-9]+\.[0-9]+\.[0-9]+) \(x86_64-[^\x00]+\)\x00")


def _file(root, relative):
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Qt: verlinkter Pfad im Paket: {path}")
    if not path.is_file():
        raise ValueError(f"Qt: Paketdatei fehlt: {path}")
    return path


def _check_metadata(root, site, distribution, version, *, optional=False):
    entries = [
        path
        for path in (root / site).glob("*.dist-info")
        if path.name.partition("-")[0].lower() == distribution
    ]
    if optional and not entries:
        return
    expected = f"{distribution}-{version}.dist-info"
    if len(entries) != 1 or entries[0].name.lower() != expected:
        raise ValueError(f"Qt: genau ein {expected} erforderlich")
    metadata = _file(root, site / entries[0].name / "METADATA")
    headers = BytesHeaderParser().parsebytes(metadata.read_bytes())
    names = [name.lower().replace("-", "_") for name in headers.get_all("Name", [])]
    if names != [distribution] or headers.get_all("Version") != [version]:
        raise ValueError(f"Qt: {metadata} passt nicht zu {distribution} {version}")


def check_qt_runtime(root, package):
    """Check the two supported amd64 layouts, before or after standalone renaming."""
    component = package.removesuffix("-standalone")
    runtime, minimum = RUNTIMES[component]
    if package != component:
        runtime += "-standalone"
    reader = component == READER
    site = Path(runtime) / (
        "_internal" if reader else "runtime/lib/python3.12/site-packages"
    )
    libs = site if reader else site / "PySide6/Qt/lib"
    core = _file(root, libs / "libQt6Core.so.6")
    if list((root / runtime).rglob(core.name)) != [core]:
        raise ValueError(f"{package}: mehrere QtCore-Bibliotheken im Paket")
    raw = core.read_bytes()
    builds = QT_BUILD.findall(raw)
    if (
        not raw.startswith(b"\x7fELF")
        or len(builds) != 1
        or b"\0" + builds[0] + b"\0" not in raw
    ):
        raise ValueError(
            f"{package}: Qt-Version in {core.name} fehlt oder ist uneindeutig"
        )
    version = builds[0].decode("ascii")
    numbers = tuple(map(int, version.split(".")))
    # The first 6.12 release predates the correction in the 6.11 line.
    if numbers[0] != 6 or numbers < minimum or numbers == (6, 12, 0):
        floor = ".".join(map(str, minimum))
        raise ValueError(
            f"{package}: Qt {version} unzulässig, mindestens Qt {floor} und ab 6.12 mindestens 6.12.1 erforderlich"
        )
    for dist in ("pyside6_essentials", "shiboken6"):
        _check_metadata(root, site, dist, version)
    # The browser uses the Essentials wheel without the PySide6 metapackage.
    _check_metadata(root, site, "pyside6", version, optional=not reader)
    abi = f"{numbers[0]}.{numbers[1]}"
    for relative in (
        site / "PySide6/QtCore.abi3.so",
        (site if reader else site / "PySide6") / f"libpyside6.abi3.so.{abi}",
        (site if reader else site / "shiboken6") / f"libshiboken6.abi3.so.{abi}",
    ):
        with _file(root, relative).open("rb") as handle:
            if handle.read(4) != b"\x7fELF":
                raise ValueError(f"{package}: ungültige Qt-Bibliothek {relative}")
    return version


def check_qt_deb(deb, expected_package, *, reader_inventory=None):
    """Recheck a locally built or pinned DEB before publishing it."""
    fields = subprocess.check_output(
        ["dpkg-deb", "-f", deb, "Package", "Architecture"], text=True
    ).splitlines()
    if fields != [f"Package: {expected_package}", "Architecture: amd64"]:
        raise ValueError(f"Unerwartetes Qt-Paket: {deb}")
    with TemporaryDirectory(prefix="netmon-qt-") as directory:
        subprocess.run(["dpkg-deb", "--extract", deb, directory], check=True)
        packages = RUNTIMES if expected_package == "netmon" else (expected_package,)
        versions = {name: check_qt_runtime(Path(directory), name) for name in packages}
        if reader_inventory is not None:
            from netmon_reader_runtime import check_payload

            name = READER if expected_package == "netmon" else expected_package
            check_payload(
                Path(directory) / "opt" / name / "_internal", reader_inventory
            )
        return versions
