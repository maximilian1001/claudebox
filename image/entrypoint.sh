#!/bin/bash
# Prepares the user as root, then drops privileges. Also works when started with `user:` (setup is skipped then).
set -euo pipefail
export HOME=/home/dev
if [ "$(id -u)" = 0 ]; then
  uid="${PUID:-1000}" gid="${PGID:-1000}"
  [ "$uid" != 0 ] || { echo "PUID must not be 0: Claude Code refuses some modes as root" >&2; exit 1; }
  groupmod -o -g "$gid" dev
  usermod -o -u "$uid" -g "$gid" dev 2>/dev/null
  mkdir -p "$HOME"
  [ "$(stat -c %u:%g "$HOME")" = "$uid:$gid" ] || chown "$uid:$gid" "$HOME"
  rm -f /etc/sudoers.d/claudebox
  case "${CLAUDEBOX_SUDO:-0}" in
    1|true|yes|on) echo 'dev ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/claudebox; chmod 440 /etc/sudoers.d/claudebox ;;
  esac
  exec setpriv --reuid "$uid" --regid "$gid" --init-groups /usr/lib/claudebox/run.sh
fi
exec /usr/lib/claudebox/run.sh
