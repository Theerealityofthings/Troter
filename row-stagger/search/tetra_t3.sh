#!/usr/bin/env bash
# Tetra layout search with 3 keys per thumb, TIME-BOXED.
#   bash tetra_t3.sh [total minutes]      (default 712 = 11 h 52 min, so it ends within 12 hours)
#
# Thumbs: one thumb has Shift, Magic and (optionally) a thumb letter, the other Enter, Space and the
# same letter. Capitals (Shift) and line breaks (Enter) are typed and scored. The typist presses
# whichever copy of a doubled letter fits the keys around it (thumb letter: one copy per thumb;
# a finger letter may also get a second key on the other hand).
#
# Stage 1  (~40 min) every thumb setup alone, quick search on the 1/4 + 1/2 board: no thumb letter;
#          9 thumb letters, each on both thumbs, on one thumb only, or keeping its finger key plus a
#          copy on one thumb; 14 finger letters with a second key on the other hand; both copy rules
# Stage 1b (~5 min)  the 3 best thumb letters x the 3 best second keys together
# Stage 2  (until 3 h) the 4 best setups (+ no thumb letter, as the reference) on all
#          9 staggers (quick), then the full search on the best 9 board + setup pairs, 2x each
# Then     the best layouts on all 81 left/right boards; every key order on the thumbs (72)
# Stage 3  (the rest) the 3 best boards + thumb setups get the deep search, 6x each
# Live results: results/<stage>/summary.txt ; timeline: tetra_t3_log.txt
H="$(cd "$(dirname "$0")" && pwd)"; S="$H/run.sh"; LOG="$H/tetra_t3_log.txt"
# time kept back at the end of each time-boxed stage for the polish and the rule search (the
# 3-key thumb corpus takes longer to build than the old one); the rule search also stops at the deadline
export TETRA_RESERVE="${TETRA_RESERVE:-3300}"
B="--corpus iweb10m --seeds 12 --keys16 --t3 --step 0.25"
exec 8>"$H/.final.lock"
if ! flock -n 8; then echo "A Tetra search is already running. Stop it first with Ctrl+C in its terminal."; exit 1; fi
TOTAL_MIN="${1:-712}"
START=$(date +%s)
TAG=$(date +%m%d-%H%M)
D2=$((START + ${T3_D2_MIN:-180} * 60))
END=$((START + TOTAL_MIN * 60))
BOARD='[["flat",[-1,-1,-1,-1,-1,-1],[-2,-2,-2,-2,-2,-2]]]'
echo "=== $(date '+%H:%M') run planned to end about $(date -d @$END '+%H:%M')" | tee -a "$LOG"
rm -f "$H"/deep_patterns_*.json
step() { echo "=== $(date '+%H:%M') START $1" | tee -a "$LOG"; shift; bash "$S" "$@"; echo "=== $(date '+%H:%M') END (exit $?)" | tee -a "$LOG"; }

python3 "$H/t3_plan.py" singles "$H/t3_singles.json" | tee -a "$LOG"
P1GEN="${T3_P1GEN:-100}"
step "1 every thumb setup alone (quick)" grid --patterns "$BOARD" --configs "$H/t3_singles.json" --top 0 --p1gen $P1GEN --out "t3_${TAG}_stage1" $B

python3 "$H/t3_plan.py" combos "$H/t3_combos.json" "$H/results/t3_${TAG}_stage1" | tee -a "$LOG"
step "1b thumb letter + second key together (quick)" grid --patterns "$BOARD" --configs "$H/t3_combos.json" --top 0 --p1gen $P1GEN --out "t3_${TAG}_stage1b" $B

python3 "$H/t3_plan.py" top "$H/t3_top.json" 4 "$H/results/t3_${TAG}_stage1" "$H/results/t3_${TAG}_stage1b" | tee -a "$LOG"
step "2 best setups x 9 staggers, full search (until about $(date -d @$D2 '+%H:%M'))" grid --uniform --pinky-only --configs "$H/t3_top.json" --top 9 --gen 100000 --repeats 2 --deadline $D2 --bench --out "t3_${TAG}_stage2" $B $T3_STAGE2_TEST

echo "=== $(date '+%H:%M') picking the 3 best boards and thumb key orders" | tee -a "$LOG"
python3 "$H/final_stage2.py" "$START" 3 | tee -a "$LOG"
for f in "$H"/deep_patterns_*.json; do
  [ -e "$f" ] || continue
  share=$(basename "$f" .json); share=${share#deep_patterns_}
  step "3 deep search (until about $(date -d @$END '+%H:%M'))" grid --patterns "$f" --share-mm "$share" --gen 1000000 --repeats 6 --deadline $END --bench --out "t3_${TAG}_stage3" $B $T3_STAGE3_TEST
  rm -f "$f"
done
echo "=== $(date '+%H:%M') ALL DONE" | tee -a "$LOG"
