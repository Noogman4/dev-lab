#!/usr/bin/env bash
# Offline rebuild of both runtime inputs. No worktrees or developer installs.
set -euo pipefail
umask 022
root=$(cd "$(dirname "$0")/.." && pwd -P)
if [[ $# != 4 ]]; then
    echo "Usage: $0 READER_REPO BROWSER_REPO WHEEL_DIR NEW_OUTPUT_DIR" >&2
    exit 2
fi
reader=$(realpath -e "$1")
browser=$(realpath -e "$2")
wheels=$(realpath -e "$3")
# Use the same system tools that the host inventory checks.
export PATH=/usr/bin:/bin
python3 -IB "$root/scripts/netmon_reader_runtime.py" --check-host
mkdir -m 700 -- "$4"
out=$(realpath -e "$4")
work=$(mktemp -d "$out/.build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
source "$root/scripts/netmon_component_build.sh"
prepare_component_build
mkdir secure-browser scripts
source_field() {
    python3 -I -c 'import json, sys
with open(sys.argv[1]) as f:
    print(json.load(f)[sys.argv[2]][sys.argv[3]])' "$root/packaging/component-sources.json" "$1" "$2"
}
reader_commit=$(source_field netmon-linux-reader commit)
browser_commit=$(source_field netmon-secure-browser commit)
reader_version=$(source_field netmon-linux-reader version)
[[ "$reader_commit" =~ ^[0-9a-f]{40}$ && "$browser_commit" =~ ^[0-9a-f]{40}$ ]]
git -C "$browser" archive "$browser_commit" | tar -xf - -C secure-browser
cp "$root/scripts/"{build_netmon_secure_browser_deb,netmon_browser_apparmor_packaging,netmon_qt_runtime}.py scripts/
mkdir -p netmon/ui/assets packaging
cp "$root/netmon/ui/assets/secure-browser.png" netmon/ui/assets/
cp "$root/packaging/netmon-browser-bwrap" packaging/
python3 -m venv venv-b
venv-b/bin/python -m pip install --no-compile PySide6-Essentials==6.11.3 shiboken6==6.11.3
venv-b/bin/python -m pip check
venv-b/bin/python scripts/build_netmon_secure_browser_deb.py --output "$work/secure-browser-amd64.deb"
build_reader_input
component_dir=$(python3 -IB -c 'import sys
sys.path.insert(0,sys.argv[1])
from build_netmon_standalone_download_debs import COMPONENT_DIR
print(COMPONENT_DIR)' "$root/scripts")
for deb in secure-browser-amd64.deb linux-command-reader-amd64.deb; do
    package=$(dpkg-deb -f "$deb" Package)
    hash=$(sha256sum "$deb" | cut -d' ' -f1)
    if [[ "$(dpkg-deb -f "$deb" Version)" != "$(source_field "$package" version)" ||
          "$hash" != "$(source_field "$package" sha256)" ]] ||
       ! grep -Fxq "$hash  $component_dir/$deb" "$root/packaging/release-assets.sha256"; then
        echo "Rebuild differs from release pin: $deb ($hash)" >&2
        exit 1
    fi
    sha256sum "$deb"
done
mv ./*.deb "$out/"
