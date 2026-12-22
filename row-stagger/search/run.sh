#!/usr/bin/env bash
# Tetra board-shape search.
#   bash run.sh pinky   pinky column (stagger + splay) with free per-key top/bottom offsets  [default]
#   bash run.sh grid    every half-key row-stagger pattern, flat and golden column stagger
# Extra options go to the search script, e.g.  bash run.sh pinky --share-mm 9
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
MODE="${1:-pinky}"; shift || true
# only one search at a time: several at once overload the computer
exec 9>"$HERE/.search.lock"
if ! flock -n 9; then echo "Another Tetra search is already running. Stop it first:  pkill -f search_all.py; pkill -f tetra_mana"; exit 1; fi
if [ -n "$TETRA_NO_BUILD" ] && [ -x build/tetra_mana ]; then
  echo "Using the existing build (TETRA_NO_BUILD is set)"
else
echo "Building patched mana2 from ~/Downloads/mana2 ..."
# each run gets its own build, worker and results folders, so two runs can't collide
rm -rf build.new
cp -r ~/Downloads/mana2 build.new
cp -r patch/. build.new/
(cd build.new && go build -o tetra_mana ./cmd/cli)
rm -rf build && mv build.new build
fi
if [ "$MODE" = grid ]; then
  nice -n 10 python3 search_all.py "$@" 2>&1 | tee "results_log_grid_$(date +%H%M%S).txt"
else
  nice -n 10 python3 search_pinky.py "$@" 2>&1 | tee "results_log_pinky_$(date +%H%M%S).txt"
fi
