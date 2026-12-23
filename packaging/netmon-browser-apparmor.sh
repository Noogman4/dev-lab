#!/bin/sh
set -eu

[ -z "${DPKG_ROOT:-}" ] || exit 0
profile=${2:-/usr/share/netmon/apparmor/netmon-browser}
policy=/etc/apparmor.d/${profile##*/}
parser=/usr/sbin/apparmor_parser
enabled=/sys/module/apparmor/parameters/enabled
namespaces=/sys/kernel/security/apparmor/features/namespaces/mask
restriction=/proc/sys/kernel/apparmor_restrict_unprivileged_userns

case "$1" in
    configure)
        if [ ! -x "$parser" ] || [ ! -f /etc/apparmor.d/abi/4.0 ] ||
            [ ! -r "$enabled" ] || [ "$(/bin/cat "$enabled")" != Y ] ||
            [ ! -r "$namespaces" ] || ! /usr/bin/grep -qw userns_create "$namespaces" ||
            [ ! -r "$restriction" ] || [ "$(/bin/cat "$restriction")" != 1 ]; then
            exit 0
        fi
        if [ -e "/etc/apparmor.d/disable/${profile##*/}" ]; then
            exit 0
        fi
        if [ -e "$policy" ] || [ -L "$policy" ]; then
            if [ "$(/usr/bin/readlink "$policy" || true)" != "$profile" ]; then
                echo "NetMon: lokales AppArmor-Profil bleibt erhalten: $policy" >&2
                exit 0
            fi
        fi
        # Load the policy immediately and retain its entry for normal boots.
        "$parser" -r -T "$profile"
        if [ ! -L "$policy" ]; then
            /usr/bin/ln -sT "$profile" "$policy"
        fi
        ;;
    remove|deconfigure)
        if [ "$(/usr/bin/readlink "$policy" || true)" = "$profile" ]; then
            if [ -x "$parser" ] && [ -r "$enabled" ] &&
                [ "$(/bin/cat "$enabled")" = Y ]; then
                "$parser" -R "$profile" || true
            fi
            /usr/bin/unlink "$policy"
        fi
        ;;
esac
