#!/bin/sh
# Started by ttyd for every browser terminal. $1 comes from the URL.
case "$1" in
  *[!0-9a-f]*|"") echo "invalid chat id"; exit 1 ;;
esac
exec tmux -L "${CLAUDEBOX_TMUX_SOCKET:-claudebox}" attach-session -t "=c-$1"
