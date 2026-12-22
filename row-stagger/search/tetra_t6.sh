#!/usr/bin/env bash
# Tetra layout search T6 (21 Dec): T5 plus weights measured from the 136M-keystroke data for lateral
# stretches (x2), the pinky alt key (now counted as off the home row) and inward same-hand pairs (a bonus,
# half the measured size). Starts from T5's best layouts. 14 search workers by default (TETRA_WORKERS),
# so the desktop stays usable. TIME-BOXED.
#   bash tetra_t6.sh [total minutes]      (default 360 = 6 h: stage 2 2.5 h, then a 3.5 h deep search, 2 per board)
#
# New in T5 (details in HOW_TO_RUN.txt): the pinky alt key is back on both halves (the home-row key just
# outside the pinky), so " and ? get keys of their own; : and ! sit on Shift of the punctuation keys and
# are typed as Shift + key (Shift held through spaces into a capital or another Shift symbol); the search
# picks which key carries which (30 ways, after every rule round), and at the end of the deep search a
# key may trade its base and Shift symbols. Reach, bottom row, scissors, skip scissors and the Shift press
# are weighted from the 136M-keystroke data; rescuing a same-finger pair across top and bottom rows costs
# less. Chat emoji codes, web addresses and smileys are taken out of the text first.
#
# The scoring (patch/, details in HOW_TO_RUN.txt): scissor weights from finger-independence data,
# natural finger drift (splay), the helper finger's own weight on covers (a pinky covering for the
# ring costs more), covers that dodge a stretch or scissor (charged like other covers), and
# crowding judged by where a key sits.
#
# Boards: the top and the bottom row 1/2 or 1/4 key toward the pinky, at least one of them 1/2
# (4 boards: 1/2-1/2, 1/2-1/4, 1/2-straight, 1/4-1/2; chosen 21 Dec under the gradual stacking rule). No thumb letter: Shift + Magic on one
# thumb, Enter + Space on the other (every key order is tried later).
# Stage 2  (until 2 h 30 min) full search on the 4 boards, 2x each
# Then     the best layouts on all 16 left/right boards (each hand one of the same 4),
#          a short polish of the most promising, every key order on the thumbs (72)
# Stage 3  (the rest) the 3 best boards get the deep search, 2x each (T6_REPEATS3; T4/T5 runs: all 6 repeats came out the same)
# Live results: results/<stage>/summary.txt ; timeline: tetra_t5_log.txt
H="$(cd "$(dirname "$0")" && pwd)"; S="$H/run.sh"; LOG="$H/tetra_t6_log.txt"

# one Tetra search at a time on this computer: refuse to start while a run in another Tetra_T*
# folder (Tetra_T4) or any search is still going
for L in "$H"/../Tetra_T*/.final.lock; do
  [ -e "$L" ] || continue
  [ "$(cd "$(dirname "$L")" && pwd)" = "$H" ] && continue
  if ! flock -n "$L" true; then
    echo "The run in $(cd "$(dirname "$L")" && pwd) is still going. Stop it first: Ctrl+C in its terminal."; exit 1
  fi
done
if pgrep -f "search_all.py" >/dev/null; then
  echo "A Tetra search is still running. Stop it first: Ctrl+C in its terminal."; exit 1
fi

export TETRA_SPLAY=1          # natural finger drift (geo.py)
export TETRA_PINKY_ALT=1      # the pinky alt key on both halves (geo.py; 0 = the board without it)
# per-hand boards (final_stage2.py): each hand one of the same 3 top/bottom pairs, every left/right mix (16)
export T5_HAND_PAIRS="-2,-2 -2,-1 -2,0 -1,-2"
# time kept back at the end of each time-boxed stage for the polish and the rule search
export TETRA_RESERVE="${TETRA_RESERVE:-3300}"
B="--corpus iweb10m --seeds 12 --keys16 --t3 --step 0.25 --workers ${TETRA_WORKERS:-14}"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "A Tetra search is already running in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
TOTAL_MIN="${1:-360}"
START=$(date +%s)
TAG=$(date +%m%d-%H%M)
D2=$((START + ${T4_D2_MIN:-150} * 60))
END=$((START + TOTAL_MIN * 60))
Z='[0,0,0,0,0,0]'; Q='[-1,-1,-1,-1,-1,-1]'; HALF='[-2,-2,-2,-2,-2,-2]'
# per hand, top/bottom row: 1/2-1/2, 1/2-1/4, 1/4-1/2 key toward the pinky (3). T6 (21 Dec): the two boards
# with a straight row were last in every run (T4, T5, T6 quick: 1.7-11 points behind) and are left out
BOARDS="[[\"flat\",$HALF,$HALF],[\"flat\",$HALF,$Q],[\"flat\",$HALF,$Z],[\"flat\",$Q,$HALF]]"
echo "=== $(date '+%H:%M') T6 run (T5 + measured stretch, pinky alt key and inward-pair weights, ${TETRA_WORKERS:-14} workers) planned to end about $(date -d @$END '+%H:%M')" | tee -a "$LOG"
rm -f "$H"/deep_patterns_*.json
step() { echo "=== $(date '+%H:%M') START $1" | tee -a "$LOG"; shift; bash "$S" "$@"; echo "=== $(date '+%H:%M') END (exit $?)" | tee -a "$LOG"; }

step "2 full search on the 4 boards (until about $(date -d @$D2 '+%H:%M'))" grid --patterns "$BOARDS" --configs "$H/t5_configs.json" --p1gen "${T4_P1GEN:-40}" --gen "${T4_GEN2:-100000}" --repeats 2 --deadline $D2 --bench --out "t6_${TAG}_stage2" $B

echo "=== $(date '+%H:%M') picking the 3 best boards and thumb key orders" | tee -a "$LOG"
python3 "$H/final_stage2.py" "$START" 3 | tee -a "$LOG"
export T5_FLIPS=1   # deep search only: at the end a punctuation key may trade its base and Shift symbols
for f in "$H"/deep_patterns_*.json; do
  [ -e "$f" ] || continue
  share=$(basename "$f" .json); share=${share#deep_patterns_}
  step "3 deep search (until about $(date -d @$END '+%H:%M'))" grid --patterns "$f" --share-mm "$share" --gen "${T4_GEN3:-1000000}" --repeats "${T6_REPEATS3:-2}" --deadline $END --bench --out "t6_${TAG}_stage3" $B
  rm -f "$f"
done
echo "=== $(date '+%H:%M') ALL DONE" | tee -a "$LOG"
