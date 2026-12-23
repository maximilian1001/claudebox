#!/bin/bash
set -uo pipefail
export HOME=/home/dev USER=dev SHELL=/bin/bash
export PATH="$HOME/.local/bin:$HOME/go/bin:$PATH" NPM_CONFIG_PREFIX="$HOME/.local"
cd "$HOME" || exit 1
for f in .bashrc .profile; do [ -e "$f" ] || cp "/etc/skel/$f" "$f"; done

# Claude Code lives in the persistent home and updates itself there; it is not part of the image.
if [ -z "${CLAUDEBOX_CLAUDE_BIN:-}" ] && ! command -v claude >/dev/null; then
  echo "installing Claude Code (${CLAUDEBOX_CLAUDE_CHANNEL:-latest}) ..."
  tmp=$(mktemp)
  if curl -fsSL --retry 3 https://claude.ai/install.sh -o "$tmp"; then bash "$tmp" "${CLAUDEBOX_CLAUDE_CHANNEL:-latest}"; fi
  rm -f "$tmp"
  command -v claude >/dev/null || echo "WARNING: installation failed, restart the container to try again" >&2
fi

# Own setup steps: mount scripts into /etc/claudebox/init.d or create ~/.claudebox/init.sh
for f in /etc/claudebox/init.d/*.sh "$HOME/.claudebox/init.sh"; do
  if [ -r "$f" ]; then echo "running $f"; bash "$f" || echo "WARNING: $f failed" >&2; fi
done

trap 'kill $(jobs -p) 2>/dev/null; wait; exit 0' TERM INT
python3 -u /usr/lib/claudebox/app/claudebox.py &
ttyd -i 127.0.0.1 -p 7681 -b /term -W -a -O -d 3 -t disableLeaveAlert=true -t disableResizeOverlay=true -t disableReconnect=true -t fontSize="${CLAUDEBOX_FONT_SIZE:-13}" \
  -t fontFamily="${CLAUDEBOX_FONT_FAMILY:-ClaudeboxMono, ClaudeboxSymbols, ui-monospace, Menlo, Consolas, Liberation Mono, DejaVu Sans Mono, Roboto Mono, monospace}" \
  -t 'theme={"background":"#1b1a19","cursor":"#eb9a78","selectionBackground":"#c15f3c80"}' /usr/lib/claudebox/attach.sh &
XDG_DATA_HOME=/tmp/caddy XDG_CONFIG_HOME=/tmp/caddy caddy run --config /etc/claudebox/Caddyfile --adapter caddyfile &
wait -n
echo "a service stopped, exiting" >&2
exit 1
