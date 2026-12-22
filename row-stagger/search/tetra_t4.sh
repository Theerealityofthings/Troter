#!/usr/bin/env bash
# Tetra layout search with the more realistic scoring (20 Dec evening), TIME-BOXED.
#   bash tetra_t4.sh [total minutes]      (default 712 = 11 h 52 min, so it ends within 12 hours)
#
# The scoring (patch/, details in HOW_TO_RUN.txt): scissor weights from finger-independence data,
# natural finger drift (splay), the helper finger's own weight on covers (a pinky covering for the
# ring costs more), covers that dodge a stretch or scissor (charged like other covers), and
# crowding judged by where a key sits.
#
# Boards: the top and the bottom row each 1/4 or 1/2 key toward the pinky (4 boards). No thumb
# letter: Shift + Magic on one thumb, Enter + Space on the other (every key order is tried later).
# Stage 2  (until 2 h 30 min) full search on the 4 boards, 2x each
# Then     the best layouts on all 16 left/right boards (each hand's top and bottom row 1/4 or 1/2),
#          a short polish of the most promising, every key order on the thumbs (72)
# Stage 3  (the rest) the 3 best boards get the deep search, 6x each
# Live results: results/<stage>/summary.txt ; timeline: tetra_t4_log.txt
H="$(cd "$(dirname "$0")" && pwd)"; S="$H/run.sh"; LOG="$H/tetra_t4_log.txt"

# one Tetra search at a time on this computer: refuse to start while a run in another Tetra_T*
# folder (tonight's Tetra_T3) or any search is still going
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
export T4_LEVELS="-1,-2"      # per-hand boards: each row 1/4 or 1/2 key toward the pinky
# time kept back at the end of each time-boxed stage for the polish and the rule search
export TETRA_RESERVE="${TETRA_RESERVE:-3300}"
B="--corpus iweb10m --seeds 12 --keys16 --t3 --step 0.25"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "A Tetra search is already running in this folder. Stop it first with Ctrl+C in its terminal."; exit 1; fi
TOTAL_MIN="${1:-712}"
START=$(date +%s)
TAG=$(date +%m%d-%H%M)
D2=$((START + ${T4_D2_MIN:-150} * 60))
END=$((START + TOTAL_MIN * 60))
Q='[-1,-1,-1,-1,-1,-1]'; HALF='[-2,-2,-2,-2,-2,-2]'
BOARDS="[[\"flat\",$HALF,$HALF],[\"flat\",$HALF,$Q],[\"flat\",$Q,$HALF],[\"flat\",$Q,$Q]]"
echo "=== $(date '+%H:%M') realistic-scoring run planned to end about $(date -d @$END '+%H:%M')" | tee -a "$LOG"
rm -f "$H"/deep_patterns_*.json
step() { echo "=== $(date '+%H:%M') START $1" | tee -a "$LOG"; shift; bash "$S" "$@"; echo "=== $(date '+%H:%M') END (exit $?)" | tee -a "$LOG"; }

step "2 full search on the 4 boards (until about $(date -d @$D2 '+%H:%M'))" grid --patterns "$BOARDS" --configs "$H/t4_configs.json" --p1gen "${T4_P1GEN:-40}" --gen "${T4_GEN2:-100000}" --repeats 2 --deadline $D2 --bench --out "t4_${TAG}_stage2" $B

echo "=== $(date '+%H:%M') picking the 3 best boards and thumb key orders" | tee -a "$LOG"
python3 "$H/final_stage2.py" "$START" 3 | tee -a "$LOG"
for f in "$H"/deep_patterns_*.json; do
  [ -e "$f" ] || continue
  share=$(basename "$f" .json); share=${share#deep_patterns_}
  step "3 deep search (until about $(date -d @$END '+%H:%M'))" grid --patterns "$f" --share-mm "$share" --gen "${T4_GEN3:-1000000}" --repeats 6 --deadline $END --bench --out "t4_${TAG}_stage3" $B
  rm -f "$f"
done
echo "=== $(date '+%H:%M') ALL DONE" | tee -a "$LOG"
