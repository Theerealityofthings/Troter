#!/usr/bin/env bash
# Tetra layout search T16 (22 Dec): 1/2 top, 1/2 bottom, nothing held in place. What changed: CHANGES.txt, "T16".
#   bash tetra_t16.sh [total minutes]      (default 420 = 7 h). Stop with Ctrl+C.
# If another search is still going, this waits for it to finish and then starts by itself.
# Live results: results/t16_<date-time>/summary.txt (updated every half minute)
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "T16 is already running or waiting in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
busy() {
  local L
  for L in "$H"/../Tetra_T*/.final.lock; do
    [ -e "$L" ] || continue
    [ "$(cd "$(dirname "$L")" && pwd)" = "$H" ] && continue
    flock -n "$L" true || return 0
  done
  pgrep -f "^(nice -n 10 )?python3 search_(all|t8|t9)\.py" >/dev/null
}
if busy; then
  echo "$(date +%H:%M)  Another Tetra search is still going. T16 will start by itself when it finishes. Leave this window open."
  while busy; do sleep 20; done
  sleep 5; echo "$(date +%H:%M)  It finished. Starting T16."
fi
export TETRA_SPLAY=1 TETRA_PINKY_ALT=1 TETRA_CORPUS=mix9
W="${TETRA_WORKERS:-14}"; export GOMAXPROCS=$(( $(nproc) / W > 0 ? $(nproc) / W : 1 ))
if [ -n "$TETRA_NO_BUILD" ] && [ -x build/tetra_mana ]; then echo "Using the existing build"; else
  echo "Building the scorer from ~/Downloads/mana2 ..."
  rm -rf build.new && cp -r ~/Downloads/mana2 build.new && cp -r patch/. build.new/ && (cd build.new && go build -o tetra_mana ./cmd/cli) || { echo "The build failed."; exit 1; }
  rm -rf build && mv build.new build
fi
command -v gcc >/dev/null && gcc -O2 -shared -fPIC -o libfast.new fast.c 2>/dev/null && mv libfast.new libfast.so   # (else the one that came along is used)
cp -f mix9 build/data/corpus_raw/mix9 || { echo "The text file mix9 is missing."; exit 1; }
TAG="t16_$(date +%m%d-%H%M)"
nice -n 10 python3 search_t9.py --minutes "${1:-420}" --workers "$W" --out "$TAG" 2>&1 | tee "log_$TAG.txt"
