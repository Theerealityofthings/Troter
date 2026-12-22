#!/usr/bin/env bash
# Tetra layout search T7 (21 Dec): T6 after a full review of the code. What was fixed: CHANGES.txt, "T7".
# Starts from the best layouts so far, re-polished under the fixed rules. 14 search workers (TETRA_WORKERS).
#   bash tetra_t7.sh [total minutes]      (default 360 = 6 h: stage 2 2.5 h, then a 3.5 h deep search, 2 per board)
# Boards (top/bottom row toward the pinky): 1/2-1/2, 1/2-1/4, 1/2-straight, 1/4-1/2. No thumb letter: Shift + Magic
# on one thumb, Enter + Space on the other (every key order is tried later).
# Stage 2  (until 2 h 30 min) full search on the 4 boards, 2x each
# Then     the best layouts on all 16 left/right boards, a short polish, every key order on the thumbs (72)
# Stage 3  (the rest) the 3 best boards get the deep search, 2x each
# Live results: results/<stage>/summary.txt ; timeline: tetra_t7_log.txt
H="$(cd "$(dirname "$0")" && pwd)"; S="$H/run.sh"; LOG="$H/tetra_t7_log.txt"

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
# per-hand boards (final_stage2.py): each hand one of the same 4 top/bottom pairs, every left/right mix (16)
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
# top/bottom row boards
BOARDS="[[\"flat\",$HALF,$HALF],[\"flat\",$HALF,$Q],[\"flat\",$HALF,$Z],[\"flat\",$Q,$HALF]]"
echo "=== $(date '+%H:%M') T7 run (T6 with the reviewed scoring, ${TETRA_WORKERS:-14} workers) planned to end about $(date -d @$END '+%H:%M')" | tee -a "$LOG"
rm -f "$H"/deep_patterns_*.json
step() { echo "=== $(date '+%H:%M') START $1" | tee -a "$LOG"; shift; bash "$S" "$@"; echo "=== $(date '+%H:%M') END (exit $?)" | tee -a "$LOG"; }

step "2 full search on the 4 boards (until about $(date -d @$D2 '+%H:%M'))" grid --patterns "$BOARDS" --configs "$H/t5_configs.json" --p1gen "${T4_P1GEN:-40}" --gen "${T4_GEN2:-100000}" --repeats 2 --deadline $D2 --bench --out "t7_${TAG}_stage2" $B

echo "=== $(date '+%H:%M') picking the 3 best boards and thumb key orders" | tee -a "$LOG"
python3 "$H/final_stage2.py" "$START" 3 | tee -a "$LOG"
export T5_FLIPS=1   # deep search only: at the end a punctuation key may trade its base and Shift symbols
for f in "$H"/deep_patterns_*.json; do
  [ -e "$f" ] || continue
  share=$(basename "$f" .json); share=${share#deep_patterns_}
  step "3 deep search (until about $(date -d @$END '+%H:%M'))" grid --patterns "$f" --share-mm "$share" --gen "${T4_GEN3:-1000000}" --repeats "${T7_REPEATS3:-2}" --deadline $END --bench --out "t7_${TAG}_stage3" $B
  rm -f "$f"
done
echo "=== $(date '+%H:%M') ALL DONE" | tee -a "$LOG"
