#!/usr/bin/env bash
# QUICK CHECK of the 3-key-thumb search (about 2 h 50 min), to see results and catch problems
# before the 12-hour run. Same stages as tetra_t3.sh, shorter:
#   stage 1 + 1b  every thumb setup, quick search (40 generated layouts each)            ~20 min
#   stage 2       the best setups on all 9 staggers, full search 2x, until 1 h 30 min
#   then          per-hand boards and every thumb key order                              ~10 min
#   stage 3       short deep search until 2 h 50 min, with the layout + rules step on
# Not the final layout: use tetra_t3.sh (12 h) for that.
H="$(cd "$(dirname "$0")" && pwd)"
export T3_P1GEN=40 T3_D2_MIN=90 TETRA_RESERVE=1200 TETRA_JOINT_MIN=2580
exec bash "$H/tetra_t3.sh" 170
