#!/usr/bin/env bash
# Tetra layout search T8 (21 Dec): 1/2 top, 1/2 bottom, both hands. What changed: CHANGES.txt, "T8".
#   bash tetra_t8.sh [total minutes]      (default 180 = 3 h). Stop with Ctrl+C.
# Live results: results/t8_<date-time>/summary.txt (updated every half minute)
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H"
for L in "$H"/../Tetra_T*/.final.lock; do
  [ -e "$L" ] || continue
  [ "$(cd "$(dirname "$L")" && pwd)" = "$H" ] && continue
  if ! flock -n "$L" true; then
    echo "The run in $(cd "$(dirname "$L")" && pwd) is still going. Stop it first: Ctrl+C in its terminal."; exit 1
  fi
done
if pgrep -f "^(nice -n 10 )?python3 search_(all|t8)\.py" >/dev/null; then echo "A Tetra search is still running. Stop it first: Ctrl+C in its terminal."; exit 1; fi
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "A Tetra search is already running in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
export TETRA_SPLAY=1 TETRA_PINKY_ALT=1 TETRA_CORPUS=iweb10m
W="${TETRA_WORKERS:-14}"; export GOMAXPROCS=$(( $(nproc) / W > 0 ? $(nproc) / W : 1 ))
if [ -n "$TETRA_NO_BUILD" ] && [ -x build/tetra_mana ]; then echo "Using the existing build"; else
  echo "Building the scorer from ~/Downloads/mana2 ..."
  rm -rf build.new && cp -r ~/Downloads/mana2 build.new && cp -r patch/. build.new/ && (cd build.new && go build -o tetra_mana ./cmd/cli) || { echo "The build failed."; exit 1; }
  rm -rf build && mv build.new build
fi
TAG="t8_$(date +%m%d-%H%M)"
nice -n 10 python3 search_t8.py --minutes "${1:-180}" --workers "$W" --out "$TAG" ${T8_ONLY:+--only $T8_ONLY} 2>&1 | tee "log_$TAG.txt"
