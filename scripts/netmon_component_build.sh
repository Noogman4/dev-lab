# Shared by the pinned rebuild and the private Reader candidate builder.
# Run in a fresh private work directory with set -euo pipefail.
prepare_component_build() {
    cd "$work"
    unset PYTHONPATH PYTHONHOME PIP_CONSTRAINT PIP_TARGET PIP_PREFIX PIP_REQUIREMENT
    export HOME="$work/home" XDG_CACHE_HOME="$work/home/cache" PYTHONDONTWRITEBYTECODE=1
    export PYTHONNOUSERSITE=1 PYTHONHASHSEED=0 SOURCE_DATE_EPOCH=1797638400
    export PIP_CONFIG_FILE=/dev/null PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
    export PIP_NO_CACHE_DIR=1 PIP_FIND_LINKS="$work/wheels" GIT_NO_REPLACE_OBJECTS=1
    mkdir home wheels reader
    while read -r hash file; do
        [[ "$hash" =~ ^[0-9a-f]{64}$ && "$file" =~ ^[a-zA-Z0-9_.+-]+\.whl$ ]] || exit 1
        [[ -f "$wheels/$file" && ! -L "$wheels/$file" ]] ||
            { echo "Missing or linked wheel: $file" >&2; exit 1; }
        cp -- "$wheels/$file" wheels/
    done < "${wheel_pins:-$root/packaging/component-wheels.sha256}"
    (cd wheels && sha256sum --strict -c "${wheel_pins:-$root/packaging/component-wheels.sha256}")
}

build_reader_input() {
    git -C "$reader" archive "$reader_commit" | tar -xf - -C reader
    python3 -m venv venv-r
    py="$work/venv-r/bin/python"
    "$py" -m pip install --no-compile -r reader/requirements-dev.lock
    "$py" -m pip wheel --no-deps --no-build-isolation -w dist-wheel "$work/reader"
    "$py" -m pip install --no-compile --no-deps --find-links="$work/dist-wheel" netmon-linux-reader==0.1.0.dev0
    "$py" -m pip check
    # Keep PyInstaller's Qt libraries flat, as required by the Reader runtime check.
    grep -Ei '^(pyside6|shiboken6)' reader/requirements-dev.lock > qt.lock
    "$py" -m pip install --no-compile --no-deps --target="$work/reader-qt" -r qt.lock
    # Drop RECORD rows for pip console scripts outside the frozen bundle. Their
    # shebangs embed the temporary venv path. No deployed file is removed.
    sed -i -E '/^(\.\.\/)+bin\//d' "$work"/venv-r/lib/python3.12/site-packages/markdown-*.dist-info/RECORD \
        "$work"/reader-qt/pyside6_essentials-*.dist-info/RECORD
    PYTHONPATH="$work/reader-qt" "$py" reader/tools/build_deb.py --output "$work/result" --version "$reader_version"
    mv result/netmon-linux-reader_*_amd64.deb linux-command-reader-amd64.deb
}
