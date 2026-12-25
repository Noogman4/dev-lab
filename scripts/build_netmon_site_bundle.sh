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
begin_release_build site-build

APP_VERSION="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py")"
PKG_VERSION="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py" --website-payload)"
DOCS_VERSION="$PKG_VERSION"
RELEASE_DEB="$(python3 "$ROOT_DIR/scripts/read_netmon_version.py" --website-package)"
CURRENT_AUDIT_HTML="security-audit.html"
CURRENT_AUDIT_VERSIONED_HTML="security-audit-r13.html"
PUBLIC_DIR="$BUILD_DIR/public_html"
DIST_DOCS_DIR="$PUBLIC_DIR/dist/docs"
TOOLS_DIR="$PUBLIC_DIR/tools"
DOCS_DIR="$PUBLIC_DIR/docs"
VERIFY_DIR="$PUBLIC_DIR/verify"
EN_DIR="$PUBLIC_DIR/en"
SCREENSHOTS_DIR="$PUBLIC_DIR/screenshots"
DATA_DIR="$PUBLIC_DIR/data"
SUMS_FILE="$PUBLIC_DIR/dist/SHA256SUMS"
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

require_file "$ROOT_DIR/site/index.html"
require_file "$ROOT_DIR/site/latest-version.json"
require_file "$ROOT_DIR/site/aktuelles.html"
require_file "$ROOT_DIR/site/changelog.html"
require_file "$ROOT_DIR/site/docs.html"
require_file "$ROOT_DIR/site/downloads.html"
require_file "$ROOT_DIR/site/tour.html"
require_file "$ROOT_DIR/site/legal.html"
require_file "$ROOT_DIR/site/impressum.html"
require_file "$ROOT_DIR/site/$CURRENT_AUDIT_HTML"
require_file "$ROOT_DIR/site/security audit alt /security-audit.html"
require_file "$ROOT_DIR/site/security-audit-r3.html"
require_file "$ROOT_DIR/site/security-audit-r4.html"
require_file "$ROOT_DIR/site/security-audit-r5.html"
require_file "$ROOT_DIR/site/security-audit-r6.html"
require_file "$ROOT_DIR/site/security-audit-r7.html"
require_file "$ROOT_DIR/site/security-audit-r8.html"
require_file "$ROOT_DIR/site/security-audit-r9.html"
require_file "$ROOT_DIR/site/security-audit-r10.html"
require_file "$ROOT_DIR/site/styles.css"
require_file "$ROOT_DIR/site/theme-bright.css"
require_file "$ROOT_DIR/site/theme-dark.css"
require_file "$ROOT_DIR/site/app.js"
require_file "$ROOT_DIR/site/christmas.css"
require_file "$ROOT_DIR/site/christmas.js"
require_file "$ROOT_DIR/site/christmas.svg"
require_file "$ROOT_DIR/site/atlasaudio-merry-christmas-617590.mp3"
require_file "$ROOT_DIR/site/download.php"
require_file "$ROOT_DIR/site/download-stats.php"
require_file "$ROOT_DIR/site/download-lib.php"
require_file "$ROOT_DIR/site/download-config.php"
require_file "$ROOT_DIR/site/.htaccess"
require_file "$ROOT_DIR/site/LICENSE.txt"
require_file "$ROOT_DIR/site/THIRD_PARTY_NOTICES.md"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r2.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r3.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r4.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r5.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r7.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r6.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r8.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r9.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r10.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf"
require_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf"
require_file "$ROOT_DIR/site/security-audit-r12.html"
require_file "$ROOT_DIR/site/data/.htaccess"
require_file "$ROOT_DIR/site/en/index.html"
require_file "$ROOT_DIR/site/en/updates.html"
require_file "$ROOT_DIR/site/en/changelog.html"
require_file "$ROOT_DIR/site/en/docs.html"
require_file "$ROOT_DIR/site/en/downloads.html"
require_file "$ROOT_DIR/site/en/tour.html"
require_file "$ROOT_DIR/site/en/legal.html"
require_file "$ROOT_DIR/site/en/impressum.html"
require_file "$ROOT_DIR/site/en/security-audit.html"
require_file "$ROOT_DIR/site/screenshots/netmon-status-header-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-dns-selection-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-security-firewall-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-roots-baseline-guard-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-linux-help-glossary-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-download-scan-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-radio-projectm-tour.png"
require_file "$ROOT_DIR/site/screenshots/netmon-system-monitor-insight.png"
require_file "$ROOT_DIR/site/screenshots/netmon-clamav-insight.png"
require_file "$ROOT_DIR/site/screenshots/netmon-logs-diagnostics-insight.png"
require_file "$ROOT_DIR/site/screenshots/netmon-theme-studio-insight.png"
require_file "$ROOT_DIR/site/screenshots/netmon-table-details-insight.png"
require_file "$ROOT_DIR/site/screenshots/netmon-guided-actions-insight.png"
require_file "$ROOT_DIR/tools/Favicon.png"
require_file "$ROOT_DIR/tools/bannericon.png"
require_file "$ROOT_DIR/tools/netmon.png"
require_file "$ROOT_DIR/tools/netmon-radio.png"
require_file "$ROOT_DIR/docs/CHANGELOG.md"
require_file "$PINNED_MINISIGN_PUBKEY"
require_file "$ROOT_DIR/scripts/verify_netmon_download.sh"

ensure_no_embedded_stats_token
python3 "$ROOT_DIR/scripts/check_release_consistency.py"

mkdir -p "$DIST_DOCS_DIR" "$TOOLS_DIR" "$DOCS_DIR" "$VERIFY_DIR" "$EN_DIR" "$SCREENSHOTS_DIR" "$DATA_DIR"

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

copy_release_file "$ROOT_DIR/site/index.html" "$PUBLIC_DIR/index.html"
copy_release_file "$ROOT_DIR/site/latest-version.json" "$PUBLIC_DIR/latest-version.json"
copy_release_file "$ROOT_DIR/site/aktuelles.html" "$PUBLIC_DIR/aktuelles.html"
copy_release_file "$ROOT_DIR/site/changelog.html" "$PUBLIC_DIR/changelog.html"
copy_release_file "$ROOT_DIR/site/docs.html" "$PUBLIC_DIR/docs.html"
copy_release_file "$ROOT_DIR/site/downloads.html" "$PUBLIC_DIR/downloads.html"
copy_release_file "$ROOT_DIR/site/download1.html" "$PUBLIC_DIR/download1.html"
copy_release_file "$ROOT_DIR/site/tour.html" "$PUBLIC_DIR/tour.html"
copy_release_file "$ROOT_DIR/site/legal.html" "$PUBLIC_DIR/legal.html"
copy_release_file "$ROOT_DIR/site/impressum.html" "$PUBLIC_DIR/impressum.html"
copy_release_file "$ROOT_DIR/site/$CURRENT_AUDIT_HTML" "$PUBLIC_DIR/$CURRENT_AUDIT_HTML"
copy_release_file "$ROOT_DIR/site/$CURRENT_AUDIT_HTML" "$PUBLIC_DIR/$CURRENT_AUDIT_VERSIONED_HTML"
copy_release_file "$ROOT_DIR/site/security-audit-r12.html" "$PUBLIC_DIR/security-audit-r12.html"
copy_release_file "$ROOT_DIR/site/security-audit-r14.html" "$PUBLIC_DIR/security-audit-r14.html"
copy_release_file "$ROOT_DIR/site/security-audit-radio-standalone.html" "$PUBLIC_DIR/security-audit-radio-standalone.html"
copy_release_file "$ROOT_DIR/site/security-audit-reader-standalone.html" "$PUBLIC_DIR/security-audit-reader-standalone.html"
copy_release_file "$ROOT_DIR/site/security-audit-secure-browser-standalone.html" "$PUBLIC_DIR/security-audit-secure-browser-standalone.html"
copy_release_file "$ROOT_DIR/site/security audit alt /security-audit.html" "$PUBLIC_DIR/security-audit-r2.html"
copy_release_file "$ROOT_DIR/site/security-audit-r3.html" "$PUBLIC_DIR/security-audit-r3.html"
copy_release_file "$ROOT_DIR/site/security-audit-r4.html" "$PUBLIC_DIR/security-audit-r4.html"
copy_release_file "$ROOT_DIR/site/security-audit-r5.html" "$PUBLIC_DIR/security-audit-r5.html"
copy_release_file "$ROOT_DIR/site/security-audit-r6.html" "$PUBLIC_DIR/security-audit-r6.html"
copy_release_file "$ROOT_DIR/site/security-audit-r7.html" "$PUBLIC_DIR/security-audit-r7.html"
copy_release_file "$ROOT_DIR/site/security-audit-r8.html" "$PUBLIC_DIR/security-audit-r8.html"
copy_release_file "$ROOT_DIR/site/security-audit-r9.html" "$PUBLIC_DIR/security-audit-r9.html"
copy_release_file "$ROOT_DIR/site/security-audit-r10.html" "$PUBLIC_DIR/security-audit-r10.html"
copy_release_file "$ROOT_DIR/site/styles.css" "$PUBLIC_DIR/styles.css"
copy_release_file "$ROOT_DIR/site/theme-bright.css" "$PUBLIC_DIR/theme-bright.css"
copy_release_file "$ROOT_DIR/site/theme-dark.css" "$PUBLIC_DIR/theme-dark.css"
copy_release_file "$ROOT_DIR/site/app.js" "$PUBLIC_DIR/app.js"
copy_release_file "$ROOT_DIR/site/christmas.css" "$PUBLIC_DIR/christmas.css"
copy_release_file "$ROOT_DIR/site/christmas.js" "$PUBLIC_DIR/christmas.js"
copy_release_file "$ROOT_DIR/site/christmas.svg" "$PUBLIC_DIR/christmas.svg"
copy_release_file "$ROOT_DIR/site/atlasaudio-merry-christmas-617590.mp3" "$PUBLIC_DIR/atlasaudio-merry-christmas-617590.mp3"
copy_release_file "$ROOT_DIR/site/download.php" "$PUBLIC_DIR/download.php"
copy_release_file "$ROOT_DIR/site/download-stats.php" "$PUBLIC_DIR/download-stats.php"
copy_release_file "$ROOT_DIR/site/download-lib.php" "$PUBLIC_DIR/download-lib.php"
copy_release_file "$ROOT_DIR/site/download-config.php" "$PUBLIC_DIR/download-config.php"
copy_release_file "$ROOT_DIR/site/robots.txt" "$PUBLIC_DIR/robots.txt"
copy_release_file "$ROOT_DIR/site/sitemap.xml" "$PUBLIC_DIR/sitemap.xml"
copy_release_file "$ROOT_DIR/tools/Favicon.png" "$BUILD_DIR/Favicon.png"
convert "$BUILD_DIR/Favicon.png" -resize 256x256 "$PUBLIC_DIR/favicon.png"
rm -- "$BUILD_DIR/Favicon.png"
copy_release_file "$ROOT_DIR/tools/bannericon.png" "$PUBLIC_DIR/bannericon.png"
copy_release_file "$ROOT_DIR/site/.htaccess" "$PUBLIC_DIR/.htaccess"
copy_release_file "$ROOT_DIR/site/LICENSE.txt" "$PUBLIC_DIR/LICENSE.txt"
copy_release_file "$ROOT_DIR/site/THIRD_PARTY_NOTICES.md" "$PUBLIC_DIR/THIRD_PARTY_NOTICES.md"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" "$PUBLIC_DIR/netmon_security_audit_2026.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r2.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r2.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r3.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r3.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r4.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r4.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r5.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r5.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r7.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r7.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r6.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r6.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r8.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r8.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r9.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r9.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r10.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r10.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r11.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r11.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r12.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r12.pdf"
copy_release_file "$ROOT_DIR/site/netmon_security_audit_2026_r13.pdf" "$PUBLIC_DIR/netmon_security_audit_2026_r13.pdf"
copy_release_file "$ROOT_DIR/site/data/.htaccess" "$DATA_DIR/.htaccess"

copy_release_file "$ROOT_DIR/site/en/index.html" "$EN_DIR/index.html"
copy_release_file "$ROOT_DIR/site/en/updates.html" "$EN_DIR/updates.html"
copy_release_file "$ROOT_DIR/site/en/changelog.html" "$EN_DIR/changelog.html"
copy_release_file "$ROOT_DIR/site/en/docs.html" "$EN_DIR/docs.html"
copy_release_file "$ROOT_DIR/site/en/downloads.html" "$EN_DIR/downloads.html"
copy_release_file "$ROOT_DIR/site/en/download1.html" "$EN_DIR/download1.html"
copy_release_file "$ROOT_DIR/site/en/tour.html" "$EN_DIR/tour.html"
copy_release_file "$ROOT_DIR/site/en/legal.html" "$EN_DIR/legal.html"
copy_release_file "$ROOT_DIR/site/en/impressum.html" "$EN_DIR/impressum.html"
copy_release_file "$ROOT_DIR/site/en/security-audit.html" "$EN_DIR/security-audit.html"

for screenshot in \
  netmon-status-header-tour.png \
  netmon-dns-selection-tour.png \
  netmon-security-firewall-tour.png \
  netmon-roots-baseline-guard-tour.png \
  netmon-linux-help-glossary-tour.png \
  netmon-download-scan-tour.png \
  netmon-radio-projectm-tour.png \
  netmon-system-monitor-insight.png \
  netmon-clamav-insight.png \
  netmon-logs-diagnostics-insight.png \
  netmon-theme-studio-insight.png \
  netmon-table-details-insight.png \
  netmon-guided-actions-insight.png
do
  copy_release_file "$ROOT_DIR/site/screenshots/$screenshot" "$SCREENSHOTS_DIR/"
done

stage_website_payload

copy_release_file "$ROOT_DIR/tools/netmon.png" "$TOOLS_DIR/"
copy_release_file "$ROOT_DIR/tools/netmon-radio.png" "$TOOLS_DIR/"
copy_release_file "$ROOT_DIR/docs/CHANGELOG.md" "$DOCS_DIR/"
copy_release_file "$ROOT_DIR/docs/NETMON-RADIO-STANDALONE.md" "$DOCS_DIR/"
copy_release_file "$ROOT_DIR/docs/SECURE-BROWSER-STANDALONE.md" "$DOCS_DIR/"
copy_release_file "$ROOT_DIR/scripts/verify_netmon_download.sh" "$VERIFY_DIR/"
copy_release_file "$ROOT_DIR/scripts/verify_netmon_signature.sh" "$MINISIGN_VERIFY_SCRIPT"
chmod 755 "$VERIFY_DIR/verify_netmon_download.sh" "$MINISIGN_VERIFY_SCRIPT"

sign_website_payload

find "$PUBLIC_DIR" -type d -exec chmod 755 {} +
find "$PUBLIC_DIR" -type f -exec chmod 644 {} +
chmod 755 "$VERIFY_DIR/verify_netmon_download.sh" "$MINISIGN_VERIFY_SCRIPT"

finish_release_build site netmonroots_public_html.zip

echo "Fertig:"
echo "  Ordner: $OUTPUT_DIR/public_html"
echo "  ZIP:    $OUTPUT_DIR/netmonroots_public_html.zip"
