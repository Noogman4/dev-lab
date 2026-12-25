#!/usr/bin/env bash
# Shared production-only lifecycle. Caller must enable set -euo pipefail.

require_release_snapshot() {
  # ROOT_DIR is the private git export of NETMON_RELEASE_COMMIT made by
  # netmon_release_source.py; WORKSPACE_DIR only supplies dist/ artifacts.
  WORKSPACE_DIR="${NETMON_RELEASE_WORKSPACE:-}"
  if [[ ! "${NETMON_RELEASE_COMMIT:-}" =~ ^[0-9a-f]{40}$ \
        || -z "$WORKSPACE_DIR" || "$WORKSPACE_DIR" == "$ROOT_DIR" \
        || -e "$ROOT_DIR/.git" || ! -d "$WORKSPACE_DIR/.git" ]]; then
    echo "Release-Abbruch: Produktions-Bundles nur ueber netmon_release_source.py aus einem Commit-Snapshot." >&2
    return 1
  fi
  readonly WORKSPACE_DIR
}

begin_release_build() {
  local label="$1"
  require_release_snapshot
  OUTPUT_DIR="$WORKSPACE_DIR/dist/$label"
  RELEASE_WORK=""
  RELEASE_PREVIOUS=""
  trap 'release_cleanup "$?"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  umask 077
  local path
  for path in "$WORKSPACE_DIR/dist" "$WORKSPACE_DIR/dist/.release-work" "$WORKSPACE_DIR/dist/.release-history"; do
    if [[ -L "$path" || ( -e "$path" && ! -d "$path" ) ]]; then
      echo "Release-Abbruch: Unsicherer Ausgabepfad: $path" >&2
      return 1
    fi
    mkdir -p -- "$path"
  done
  local lock="$WORKSPACE_DIR/dist/.$label.lock"
  if [[ -L "$lock" ]]; then
    echo "Release-Abbruch: Lock-Datei darf kein Symlink sein." >&2
    return 1
  fi
  exec {RELEASE_LOCK_FD}>"$lock"
  if ! flock -n "$RELEASE_LOCK_FD"; then
    echo "Release-Abbruch: Ein Build fuer $label laeuft bereits." >&2
    return 1
  fi
  # Retain older output, but remove it from the current-success location even
  # when this attempt fails at preflight. Never present it as this build's result.
  if [[ -L "$OUTPUT_DIR" || ( -e "$OUTPUT_DIR" && ! -d "$OUTPUT_DIR" ) ]]; then
    echo "Release-Abbruch: Unsicherer Produktionspfad: $OUTPUT_DIR" >&2
    return 1
  fi
  if [[ -d "$OUTPUT_DIR" ]]; then
    RELEASE_PREVIOUS="$(mktemp -d "$WORKSPACE_DIR/dist/.release-history/$label.previous.XXXXXX")"
    python3 -c 'import os, sys; os.rename(sys.argv[1], sys.argv[2])' \
      "$OUTPUT_DIR" "$RELEASE_PREVIOUS/previous-output"
    echo "Vorheriger Build archiviert (kein Ergebnis dieses Laufs): $RELEASE_PREVIOUS" >&2
  fi
  RELEASE_WORK="$(mktemp -d "$WORKSPACE_DIR/dist/.release-work/$label.XXXXXX")"
  BUILD_DIR="$RELEASE_WORK"
}

release_cleanup() {
  local status="$1"
  if [[ -n "$RELEASE_WORK" ]]; then
    rm -rf -- "$RELEASE_WORK"
  fi
  if (( status != 0 )); then
    echo "Release fehlgeschlagen: kein neuer Produktions-Build freigegeben." >&2
  fi
}

require_release_signing() {
  if ! RELEASE_MINISIGN_BIN="$(type -P minisign)" || [[ "$RELEASE_MINISIGN_BIN" != /* ]]; then
    echo "Release-Abbruch: minisign ist nicht installiert." >&2
    return 1
  fi
  readonly RELEASE_MINISIGN_BIN
  if [[ -z "${NETMON_MINISIGN_SECRET_KEY:-}" || ! -f "$NETMON_MINISIGN_SECRET_KEY" || ! -r "$NETMON_MINISIGN_SECRET_KEY" ]]; then
    echo "Release-Abbruch: NETMON_MINISIGN_SECRET_KEY fehlt oder ist nicht lesbar." >&2
    return 1
  fi
  if [[ ! -f "$RELEASE_MINISIGN_PUBKEY" ]] || ! cmp -s "$RELEASE_MINISIGN_PUBKEY" "$PINNED_MINISIGN_PUBKEY"; then
    echo "Release-Abbruch: Der Public Key stimmt nicht mit dem Repository-Pin ueberein." >&2
    return 1
  fi
}

copy_release_file() {
  local source="$1" target="$2"
  if [[ "$target" == */ ]]; then
    target+="${source##*/}"
  fi
  # Open every source component with O_NOFOLLOW, then copy from that FD.
  # A preflight -L check alone would leave a check/use race before cp/convert.
  # Every signed input comes from the snapshot; the workspace only receives
  # the private staging directory and the outputs.
  python3 "$ROOT_DIR/scripts/copy_netmon_release_input.py" \
    --source-root "$ROOT_DIR" --destination-root "$WORKSPACE_DIR" \
    "$BUILD_DIR" "$source" "$target"
}

stage_product_downloads() {
  local name suite
  for name in linux-command-reader-amd64.deb secure-browser-amd64.deb; do
    copy_release_file "$ROOT_DIR/dist/standalone-system/reader-candidates/0.1.0~dev0+reader.2.gfa9d650/$name" "$PUBLIC_DIR/packages/$name"
  done
  copy_release_file "$ROOT_DIR/dist/radio-website/radio13/netmon-radio-amd64.deb" "$PUBLIC_DIR/packages/netmon-radio-amd64.deb"
  copy_release_file "$ROOT_DIR/packaging/standalone-downloads.sha256" "$PUBLIC_DIR/packages/SHA256SUMS"
  if [[ "$APP_VERSION" != "$PKG_VERSION" ]]; then
    suite="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py" --website-beta-suite)"
    copy_release_file "$ROOT_DIR/site/packages/$suite" "$PUBLIC_DIR/packages/$suite"
  fi
}

build_release_deb() {
  # Build documentation and DEB inside the private snapshot of the pinned
  # commit and sign only that DEB. A DEB or receipt in the workspace dist/ is
  # never read: nothing a writer of dist/ places there can be authenticated.
  local target="$1" built architecture=all
  python3 "$ROOT_DIR/scripts/build_docs_pdf.py" >&2
  built="$ROOT_DIR/dist/$RELEASE_DEB"
  if [[ "$RELEASE_DEB" == *_amd64.deb ]]; then
    architecture=amd64
    python3 "$ROOT_DIR/scripts/promote_netmon_suite_deb.py" "$built" >&2
  else
    bash "$ROOT_DIR/scripts/build_netmon_deb.sh" >&2
  fi
  RELEASE_DEB_SHA256="$(python3 "$ROOT_DIR/scripts/netmon_release_deb_receipt.py" identity \
    "$built" --version "$PKG_VERSION" --architecture "$architecture")"
  readonly RELEASE_DEB_SHA256
  copy_release_file "$built" "$target/"
  RELEASE_STAGED_DEB="$target/$RELEASE_DEB"
}

stage_release_docs() {
  # Publish the documentation built above, and only if it is byte-identical
  # to the copies inside the DEB (whose staged hash is re-checked here).
  local target="$1" name
  for name in "netmon_dokumentation_${DOCS_VERSION}.pdf" "netmon_dokumentation_${DOCS_VERSION}.html"; do
    copy_release_file "$ROOT_DIR/dist/docs/$name" "$target/"
  done
  python3 "$ROOT_DIR/scripts/netmon_release_deb_receipt.py" docs \
    "$RELEASE_STAGED_DEB" --sha256 "$RELEASE_DEB_SHA256" \
    "$target/netmon_dokumentation_${DOCS_VERSION}.pdf" \
    "$target/netmon_dokumentation_${DOCS_VERSION}.html"
}

stage_website_payload() {
  local dist="$PUBLIC_DIR/dist" name archive
  if [[ "$APP_VERSION" == "$PKG_VERSION" ]]; then
    build_release_deb "$dist"
    stage_release_docs "$DIST_DOCS_DIR"
    return
  fi
  archive="$ROOT_DIR/packaging/stable/$PKG_VERSION"
  for name in "netmon_${PKG_VERSION}_all.deb" "docs/netmon_dokumentation_${PKG_VERSION}.pdf" \
      "docs/netmon_dokumentation_${PKG_VERSION}.html" SHA256SUMS SHA256SUMS.minisig; do
    copy_release_file "$archive/$name" "$dist/$name"
  done
  bash "$ROOT_DIR/scripts/verify_netmon_signature.sh" \
    "$PINNED_MINISIGN_PUBKEY" "$dist/SHA256SUMS.minisig" "$SUMS_FILE"
  (
    cd "$dist"
    sha256sum "netmon_${PKG_VERSION}_all.deb" "docs/netmon_dokumentation_${PKG_VERSION}.pdf" \
      "docs/netmon_dokumentation_${PKG_VERSION}.html"
  ) | cmp - "$SUMS_FILE"
  RELEASE_STAGED_DEB="$dist/netmon_${PKG_VERSION}_all.deb"
  RELEASE_DEB_SHA256="$(python3 "$ROOT_DIR/scripts/netmon_release_deb_receipt.py" identity \
    "$RELEASE_STAGED_DEB" --version "$PKG_VERSION")"
  readonly RELEASE_DEB_SHA256
  python3 "$ROOT_DIR/scripts/netmon_release_deb_receipt.py" docs "$RELEASE_STAGED_DEB" \
    --sha256 "$RELEASE_DEB_SHA256" "$DIST_DOCS_DIR/netmon_dokumentation_${PKG_VERSION}.pdf" \
    "$DIST_DOCS_DIR/netmon_dokumentation_${PKG_VERSION}.html"
}

sign_website_payload() {
  if [[ "$APP_VERSION" == "$PKG_VERSION" ]]; then
    write_release_checksums
    sign_release
  else
    copy_release_file "$PINNED_MINISIGN_PUBKEY" "$MINISIGN_PUBKEY_TARGET"
  fi
}

write_release_checksums() {
  # Preserve the approved digest, rather than approving staged bytes again by
  # hashing them after the receipt check. Later gates reject any replacement.
  (
    cd "$PUBLIC_DIR/dist" || exit
    printf '%s  %s\n' "$RELEASE_DEB_SHA256" "$RELEASE_DEB"
    sha256sum \
      "docs/netmon_dokumentation_${DOCS_VERSION}.pdf" \
      "docs/netmon_dokumentation_${DOCS_VERSION}.html"
  ) > "$SUMS_FILE"
}

sign_release() {
  # The optional override was compared with this pin at preflight. Publish
  # only the workspace pin, through the same no-follow staging path.
  copy_release_file "$PINNED_MINISIGN_PUBKEY" "$MINISIGN_PUBKEY_TARGET"
  "$RELEASE_MINISIGN_BIN" -S -s "$NETMON_MINISIGN_SECRET_KEY" -m "$SUMS_FILE" -x "$PUBLIC_DIR/dist/SHA256SUMS.minisig"
  bash "$ROOT_DIR/scripts/verify_netmon_signature.sh" \
    "$MINISIGN_PUBKEY_TARGET" "$PUBLIC_DIR/dist/SHA256SUMS.minisig" "$SUMS_FILE"
}

finish_release_build() {
  local kind="$1" filename="$2"
  # Download checksums stay compatible. A second signed manifest binds the
  # complete deployable tree, excluding only itself and its own signature.
  python3 "$ROOT_DIR/scripts/verify_netmon_release_bundle.py" "$PUBLIC_DIR" \
    --kind "$kind" --write-manifest --release-deb-sha256 "$RELEASE_DEB_SHA256"
  "$RELEASE_MINISIGN_BIN" -S -s "$NETMON_MINISIGN_SECRET_KEY" \
    -m "$PUBLIC_DIR/verify/RELEASE-SHA256SUMS" \
    -x "$PUBLIC_DIR/verify/RELEASE-SHA256SUMS.minisig"
  find "$PUBLIC_DIR" -type d -exec chmod 755 {} +
  find "$PUBLIC_DIR" -type f -exec chmod 644 {} +
  chmod 755 "$PUBLIC_DIR/verify/verify_netmon_download.sh" "$MINISIGN_VERIFY_SCRIPT"
  (
    cd "$BUILD_DIR" || exit
    zip -rq "$filename" public_html
  )
  # The verifier reconstructs a fresh upload tree from the authenticated ZIP
  # bytes and atomically promotes that independent snapshot itself. The mutable
  # workspace is checked for packaging changes, then cleaned by the EXIT trap.
  python3 "$ROOT_DIR/scripts/verify_netmon_release_bundle.py" "$BUILD_DIR/$filename" \
    --kind "$kind" --upload-directory "$PUBLIC_DIR" --release-deb-sha256 "$RELEASE_DEB_SHA256" \
    --promote-to "$OUTPUT_DIR"
}
