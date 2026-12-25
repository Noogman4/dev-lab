#!/usr/bin/bash -p
set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(/usr/bin/dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
if [[ "${NETMON_RELEASE_SOURCE_DIR:-}" != "${SCRIPT_DIR%/*}" ]]; then
  # Production bundles are built only from a committed snapshot: re-run this
  # script from a private git export of the pinned HEAD commit.
  exec /usr/bin/python3 -I "$SCRIPT_DIR/netmon_release_source.py" run "${BASH_SOURCE[0]##*/}" "$@"
fi
ROOT_DIR="$NETMON_RELEASE_SOURCE_DIR"
# shellcheck source=scripts/netmon_release_common.sh
source "$ROOT_DIR/scripts/netmon_release_common.sh"
begin_release_build site-release-update

APP_VERSION="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py")"
PKG_VERSION="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py" --website-payload)"
DOCS_VERSION="$PKG_VERSION"
RELEASE_DEB="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py" --website-package)"
PUBLIC_DIR="$BUILD_DIR/public_html"
DIST_DIR="$PUBLIC_DIR/dist"
DIST_DOCS_DIR="$DIST_DIR/docs"
VERIFY_DIR="$PUBLIC_DIR/verify"
EN_DIR="$PUBLIC_DIR/en"
SUMS_FILE="$DIST_DIR/SHA256SUMS"
MINISIGN_PUBKEY_TARGET="$VERIFY_DIR/netmonroots.minisign.pub"
MINISIGN_VERIFY_SCRIPT="$VERIFY_DIR/verify_netmon_signature.sh"
PINNED_MINISIGN_PUBKEY="$ROOT_DIR/docs/security/netmonroots.minisign.pub"
RELEASE_MINISIGN_PUBKEY="${NETMON_MINISIGN_PUBKEY:-$PINNED_MINISIGN_PUBKEY}"

require_release_signing

require_file() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo "Fehlende Datei: $path" >&2
    exit 1
  fi
}

ensure_no_embedded_stats_token() {
  if grep -Eq 'stats_token"\s*=>\s*"[^"]+' "$ROOT_DIR/site/download-config.php"; then
    echo "Unsicherer Build-Abbruch: site/download-config.php enthaelt einen fest eingebauten stats_token." >&2
    echo "Bitte NETMON_STATS_TOKEN nur serverseitig setzen und keine Secrets ins Repo oder Upload-Bundle legen." >&2
    exit 1
  fi
  if grep -Eq '^[[:space:]]*SetEnv[[:space:]]+NETMON_STATS_TOKEN[[:space:]]+[^#[:space:]]+' "$ROOT_DIR/site/.htaccess" "$ROOT_DIR/site/htaccess"; then
    echo "Unsicherer Build-Abbruch: Eine htaccess-Vorlage enthaelt einen fest eingebauten NETMON_STATS_TOKEN." >&2
    echo "Bitte Tokens nur serverseitig im Hosting setzen und nicht im Repo versionieren." >&2
    exit 1
  fi
}

require_file "$ROOT_DIR/site/latest-version.json"
require_file "$ROOT_DIR/site/download-config.php"
require_file "$ROOT_DIR/site/downloads.html"
require_file "$ROOT_DIR/site/docs.html"
require_file "$ROOT_DIR/site/security-audit.html"
require_file "$ROOT_DIR/site/security-audit-r10.html"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf"
require_file "$ROOT_DIR/site/security-audit-r12.html"
require_file "$ROOT_DIR/site/en/downloads.html"
require_file "$ROOT_DIR/site/en/docs.html"
require_file "$ROOT_DIR/site/en/security-audit.html"
require_file "$PINNED_MINISIGN_PUBKEY"
require_file "$ROOT_DIR/scripts/verify_netmon_download.sh"
require_file "$ROOT_DIR/scripts/verify_netmon_signature.sh"

ensure_no_embedded_stats_token
python3 "$ROOT_DIR/scripts/check_release_consistency.py"

mkdir -p "$DIST_DOCS_DIR" "$VERIFY_DIR" "$EN_DIR" "$PUBLIC_DIR/docs"

mkdir -p "$PUBLIC_DIR/packages" "$PUBLIC_DIR/videos"
copy_release_file "$ROOT_DIR/site/products.css" "$PUBLIC_DIR/products.css"
stage_product_downloads
copy_release_file "$ROOT_DIR/site/videos/netmonroots.mp4" "$PUBLIC_DIR/videos/netmonroots.mp4"
copy_release_file "$ROOT_DIR/site/videos/netmonroots.jpg" "$PUBLIC_DIR/videos/netmonroots.jpg"
copy_release_file "$ROOT_DIR/site/videos/netmonroots-de.vtt" "$PUBLIC_DIR/videos/netmonroots-de.vtt"
copy_release_file "$ROOT_DIR/site/videos/secure-browser.mp4" "$PUBLIC_DIR/videos/secure-browser.mp4"
copy_release_file "$ROOT_DIR/site/videos/secure-browser.jpg" "$PUBLIC_DIR/videos/secure-browser.jpg"
copy_release_file "$ROOT_DIR/site/videos/linux-command-reader.mp4" "$PUBLIC_DIR/videos/linux-command-reader.mp4"
copy_release_file "$ROOT_DIR/site/videos/linux-command-reader.jpg" "$PUBLIC_DIR/videos/linux-command-reader.jpg"
copy_release_file "$ROOT_DIR/site/videos/netmon-radio.mp4" "$PUBLIC_DIR/videos/netmon-radio.mp4"
copy_release_file "$ROOT_DIR/site/videos/netmon-radio.jpg" "$PUBLIC_DIR/videos/netmon-radio.jpg"
copy_release_file "$ROOT_DIR/site/videos/netmon-radio-de.vtt" "$PUBLIC_DIR/videos/netmon-radio-de.vtt"
copy_release_file "$ROOT_DIR/docs/NETMON-RADIO-STANDALONE.md" "$PUBLIC_DIR/docs/"
copy_release_file "$ROOT_DIR/docs/SECURE-BROWSER-STANDALONE.md" "$PUBLIC_DIR/docs/"

copy_release_file "$ROOT_DIR/site/latest-version.json" "$PUBLIC_DIR/latest-version.json"
copy_release_file "$ROOT_DIR/site/download-config.php" "$PUBLIC_DIR/download-config.php"
copy_release_file "$ROOT_DIR/site/downloads.html" "$PUBLIC_DIR/downloads.html"
copy_release_file "$ROOT_DIR/site/docs.html" "$PUBLIC_DIR/docs.html"
copy_release_file "$ROOT_DIR/site/security-audit.html" "$PUBLIC_DIR/security-audit.html"
copy_release_file "$ROOT_DIR/site/security-audit.html" "$PUBLIC_DIR/security-audit-r13.html"
copy_release_file "$ROOT_DIR/site/security-audit-r12.html" "$PUBLIC_DIR/security-audit-r12.html"
copy_release_file "$ROOT_DIR/site/security-audit-r14.html" "$PUBLIC_DIR/security-audit-r14.html"
copy_release_file "$ROOT_DIR/site/security-audit-radio-standalone.html" "$PUBLIC_DIR/security-audit-radio-standalone.html"
copy_release_file "$ROOT_DIR/site/security-audit-reader-standalone.html" "$PUBLIC_DIR/security-audit-reader-standalone.html"
copy_release_file "$ROOT_DIR/site/security-audit-secure-browser-standalone.html" "$PUBLIC_DIR/security-audit-secure-browser-standalone.html"
copy_release_file "$ROOT_DIR/site/security-audit-r10.html" "$PUBLIC_DIR/security-audit-r10.html"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" "$PUBLIC_DIR/netmon_security_audit_2026.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r11.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r12.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r13.pdf"
copy_release_file "$ROOT_DIR/site/en/downloads.html" "$EN_DIR/downloads.html"
copy_release_file "$ROOT_DIR/site/en/docs.html" "$EN_DIR/docs.html"
copy_release_file "$ROOT_DIR/site/en/security-audit.html" "$EN_DIR/security-audit.html"

stage_website_payload

copy_release_file "$ROOT_DIR/scripts/verify_netmon_download.sh" "$VERIFY_DIR/"
copy_release_file "$ROOT_DIR/scripts/verify_netmon_signature.sh" "$MINISIGN_VERIFY_SCRIPT"

sign_website_payload

finish_release_build update netmonroots_release_update.zip

echo "Fertig:"
echo "  Ordner: $OUTPUT_DIR/public_html"
echo "  ZIP:    $OUTPUT_DIR/netmonroots_release_update.zip"
echo
echo "Upload fuer Release-Update:"
echo "  public_html/latest-version.json"
echo "  public_html/download-config.php"
echo "  public_html/downloads.html"
echo "  public_html/docs.html"
echo "  public_html/security-audit.html"
echo "  public_html/security-audit-r13.html"
echo "  public_html/security-audit-r12.html"
echo "  public_html/security-audit-r10.html"
echo "  public_html/netmon_security_audit_2026.pdf"
echo "  public_html/netmon_security_audit_2026_r11.pdf"
echo "  public_html/netmon_security_audit_2026_r12.pdf"
echo "  public_html/netmon_security_audit_2026_r13.pdf"
echo "  public_html/en/downloads.html"
echo "  public_html/en/docs.html"
echo "  public_html/en/security-audit.html"
echo "  public_html/dist/$RELEASE_DEB"
echo "  public_html/dist/SHA256SUMS"
echo "  public_html/dist/docs/netmon_dokumentation_${DOCS_VERSION}.pdf"
echo "  public_html/dist/docs/netmon_dokumentation_${DOCS_VERSION}.html"
echo "  public_html/verify/verify_netmon_download.sh"
echo "  public_html/verify/verify_netmon_signature.sh"
echo "  public_html/dist/SHA256SUMS.minisig"
echo "  public_html/verify/RELEASE-SHA256SUMS"
echo "  public_html/verify/RELEASE-SHA256SUMS.minisig"
echo "  public_html/verify/netmonroots.minisign.pub"
