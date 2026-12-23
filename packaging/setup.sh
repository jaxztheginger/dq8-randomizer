#!/bin/sh
# Dragon Quest VIII Randomizer setup for Linux. Unpacks itself and opens the setup window.
# Without a window:  sh THIS_FILE /folder/to/install/into
set -e
me=$(readlink -f "$0"); c="${XDG_CACHE_HOME:-$HOME/.cache}"; mkdir -p "$c"; t=$(mktemp -d "$c/dq8-setup.XXXXXX"); trap 'rm -rf "$t"' EXIT
trap 'exit 1' HUP INT TERM
tail -n +@LINES@ "$me" | tar xz -C "$t"
"$t/DQ8 Randomizer" --setup "$@"
exit 0
