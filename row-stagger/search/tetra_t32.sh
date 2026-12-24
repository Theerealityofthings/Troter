#!/usr/bin/env bash
# Tetra T32 (23 Dec, overnight): fine-tuning the prices. Each round is the same search with ONE family of prices at another level (the list: python3 variants.py);
# every round begins from the same layouts; every level runs twice and the base three times with other random numbers, to show what chance does. What changed: CHANGES.txt, "T32".
#   bash tetra_t32.sh [total minutes]      (default 540 = 9 hours: 27 rounds of 20 minutes). Stop with Ctrl+C.
# If another search is still going, this waits for it to finish and then starts by itself.
# The comparison: results/T32_ratios.txt (written again after every round). Each round: results/t32_<date-time>_<round>/summary.txt
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "T32 is already running or waiting in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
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
  echo "$(date +%H:%M)  Another Tetra search is still going. T32 will start by itself when it finishes. Leave this window open."
  while busy; do sleep 20; done
  sleep 5; echo "$(date +%H:%M)  It finished. Starting T32."
fi
export TETRA_SPLAY=1 TETRA_PINKY_ALT=1 TETRA_CORPUS=mix9
unset T30_PRICES T30_WHAT T29_LAST
W="${TETRA_WORKERS:-14}"
rm -f libtroter.so; python3 -c "import troter" || { echo "The scorer could not be built (it needs gcc and Python 3.11 or newer)."; exit 1; }
[ -s mix9 ] || { echo "The text file mix9 is missing."; exit 1; }
python3 variants.py > /dev/null || { echo "The price lists of the rounds could not be written."; exit 1; }
mapfile -t NAMES < <(python3 variants.py names ${T30_ONLY:-})      # T30_ONLY="base_s1 rules_x0p5_s1": only those rounds
R=${#NAMES[@]}; [ "$R" -lt 1 ] && { echo "No such round. The names: python3 variants.py"; exit 1; }
M="${1:-540}"; START=$(date +%s); T0="$(date +%m%d-%H%M)"; LOW="${T30_MINROUND:-6}"
echo "$(date +%H:%M)  T32: $R round(s) in $M minutes, each with one family of prices at another level. Ctrl+C stops everything."
trap 'echo "Stopped."; exit 130' INT
r=0
for N in "${NAMES[@]}"; do
  r=$(( r + 1 )); LEFT=$(( M - ($(date +%s) - START) / 60 )); MIN=$(( LEFT / (R - r + 1) )); [ "$MIN" -lt "$LOW" ] && MIN="$LOW"
  export T30_PRICES="prices_$N.toml" T30_WHAT="$(python3 variants.py what "$N")" T29_ROUND="$(python3 variants.py seed "$N")" T29_BEST=8
  TAG="t32_${T0}_$N"; echo; echo "$(date +%H:%M)  Round $r of $R, about $MIN minutes: $N = $T30_WHAT"
  nice -n 10 python3 search.py --minutes "$MIN" --workers "$W" --out "$TAG" 2>&1 | tee "log_$TAG.txt"
  env -u T30_PRICES -u T30_WHAT python3 ratios.py "$T0" > /dev/null 2>"log_ratios.txt" || echo "  (the comparison could not be written: log_ratios.txt)"
done
unset T30_PRICES T30_WHAT
echo; echo "$(date +%H:%M)  Finished. The comparison (also in results/T32_ratios.txt):"; echo
python3 ratios.py "$T0"
