#!/usr/bin/env bash
# Tetra layout search T23 (22 Dec): 1/2 top, 1/2 bottom, nothing held in place. What changed: CHANGES.txt, "T23".
#   bash tetra_t23.sh [total minutes]      (default 60 = 1 h). Stop with Ctrl+C.
# If another search is still going, this waits for it to finish and then starts by itself.
# Live results: results/t23_<date-time>/summary.txt (updated every half minute)
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "T23 is already running or waiting in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
busy() {
  local L
  for L in "$H"/../Tetra_T*/.final.lock; do
    [ -e "$L" ] || continue
    [ "$(cd "$(dirname "$L")" && pwd)" = "$H" ] && continue
    flock -n "$L" true || return 0
  done
  pgrep -f "^(nice -n 10 )?python3 search(_all|_t8|_t9)?\.py" >/dev/null
}
if busy; then
  echo "$(date +%H:%M)  Another Tetra search is still going. T23 will start by itself when it finishes. Leave this window open."
  while busy; do sleep 20; done
  sleep 5; echo "$(date +%H:%M)  It finished. Starting T23."
fi
export TETRA_SPLAY=1 TETRA_PINKY_ALT=1 TETRA_CORPUS=mix9
W="${TETRA_WORKERS:-14}"
rm -f libtroter.so; python3 -c "import troter" || { echo "The scorer could not be built (it needs gcc and Python 3.11 or newer)."; exit 1; }
[ -s mix9 ] || { echo "The text file mix9 is missing."; exit 1; }
TAG="t23_$(date +%m%d-%H%M)"
nice -n 10 python3 search.py --minutes "${1:-60}" --workers "$W" --out "$TAG" 2>&1 | tee "log_$TAG.txt"
