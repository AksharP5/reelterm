#!/bin/sh
# Films everything the README shows from demo/demo.cast. Add --record to perform the session again
# first, which needs bash, bun, git and vim.
#
#     demo/film.sh path/to/reelterm [--record]
set -eu
reelterm=$(realpath "$1")
cd "$(dirname "$0")/.."

if [ "${2-}" = --record ]; then
    "$reelterm" record --force --take demo/demo.take demo/demo.cast
fi
"$reelterm" render demo/demo.cast --cut demo/demo.cut.toml -o demo/demo.mp4
"$reelterm" render demo/demo.cast --cut demo/demo.cut.toml --zoom 1.6 --size 800x450 --fps 15 -o demo/demo.gif
for theme in $("$reelterm" themes); do
    "$reelterm" still demo/demo.cast --at 6 --title tide --theme "$theme" --size 960x540 -o "assets/$theme.png"
done
