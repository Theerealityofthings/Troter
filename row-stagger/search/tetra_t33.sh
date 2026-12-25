#!/usr/bin/env bash
# Tetra T33 (24 Dec): rules priced by how hard they are to live with, a short step with a key between counts less, both thumbs may do the same work,
# and the search sees four types of typing in equal parts (web pages, Reddit comments, typing quotes, chat).
# Each round is the same search from the same layouts: with the base prices on the mix, on ONE type of typing alone, on a balanced text (more of the
# types that lose most on the mix), or on the mix with ONE price change taken back or made stronger (the list: python3 variants.py). What changed: CHANGES.txt, "T33".
#   bash tetra_t33.sh [total minutes]      (default 220 = 3 hours 40 minutes: 10 rounds of 22 minutes). Stop with Ctrl+C.
# If another search is still going, this waits for it to finish and then starts by itself.
# The comparison, also by the type of typing: results/T33_ratios.txt (written again after every round). Each round: results/t33_<date-time>_<round>/summary.txt
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "T33 is already running or waiting in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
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
  echo "$(date +%H:%M)  Another Tetra search is still going. T33 will start by itself when it finishes. Leave this window open."
  while busy; do sleep 20; done
  sleep 5; echo "$(date +%H:%M)  It finished. Starting T33."
fi
export TETRA_SPLAY=1 TETRA_PINKY_ALT=1
unset TETRA_CORPUS
unset T30_PRICES T30_WHAT T29_LAST
W="${TETRA_WORKERS:-14}"
rm -f libtroter.so; python3 -c "import troter" || { echo "The scorer could not be built (it needs gcc and Python 3.11 or newer)."; exit 1; }
for F in type_web type_reddit type_quotes type_chat check_web check_reddit check_quotes check_chat; do [ -s "$F" ] || { echo "The text file $F is missing."; exit 1; }; done
python3 variants.py > /dev/null || { echo "The price lists of the rounds could not be written."; exit 1; }
mapfile -t NAMES < <(python3 variants.py names ${T30_ONLY:-})      # T30_ONLY="base_s1 rules_x0p5_s1": only those rounds
R=${#NAMES[@]}; [ "$R" -lt 1 ] && { echo "No such round. The names: python3 variants.py"; exit 1; }
M="${1:-220}"; START=$(date +%s); T0="$(date +%m%d-%H%M)"; LOW="${T30_MINROUND:-6}"
echo "$(date +%H:%M)  T33: $R round(s) in $M minutes, each with another text or one change to the prices. Ctrl+C stops everything."
trap 'echo "Stopped."; exit 130' INT; : > log_ratios.txt
r=0
for N in "${NAMES[@]}"; do
  r=$(( r + 1 )); LEFT=$(( M - ($(date +%s) - START) / 60 )); MIN=$(( LEFT / (R - r + 1) )); [ "$MIN" -lt "$LOW" ] && MIN="$LOW"
  export T30_PRICES="prices_$N.toml" T30_WHAT="$(python3 variants.py what "$N")" T29_ROUND="$(python3 variants.py seed "$N")" T29_BEST=8
  TXT="$(python3 variants.py corpus "$N")"      # the text this round searches on
  [ "$TXT" = BALANCE ] && TXT="$(env -u T30_PRICES -u T30_WHAT -u TETRA_CORPUS python3 ratios.py balance "$T0" 2>>log_ratios.txt | tail -1)"
  case "$TXT" in type_*) export TETRA_CORPUS="$TXT";; *) echo "  (the text of this round could not be worked out: log_ratios.txt. It uses the even mix.)"; unset TETRA_CORPUS;; esac
  TAG="t33_${T0}_$N"; echo; echo "$(date +%H:%M)  Round $r of $R, about $MIN minutes: $N = $T30_WHAT"
  nice -n 10 python3 search.py --minutes "$MIN" --workers "$W" --out "$TAG" 2>&1 | tee "log_$TAG.txt"
  env -u T30_PRICES -u T30_WHAT -u TETRA_CORPUS python3 ratios.py "$T0" > /dev/null 2>>"log_ratios.txt" || echo "  (the comparison could not be written: log_ratios.txt)"
done
unset T30_PRICES T30_WHAT TETRA_CORPUS
echo; echo "$(date +%H:%M)  Finished. The comparison (also in results/T33_ratios.txt):"; echo
python3 ratios.py "$T0"
