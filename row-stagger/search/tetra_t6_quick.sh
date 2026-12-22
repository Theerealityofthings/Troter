#!/usr/bin/env bash
# QUICK CHECK of the T6 search (Shift-stacked punctuation), about 2 hours,, to see results and catch problems
# before the 12-hour run. Same steps as tetra_t6.sh, shorter:
#   stage 2   full search on the 5 boards (top and bottom row none, 1/4 or 1/2 key toward the pinky,
#             every mix that has a 1/2),
#             2x each, until 55 min
#   then      the 25 left/right boards and every thumb key order                       ~5-10 min
#   stage 3   short deep search on the 3 best boards until 2 h, with the layout + rules step on
# Not the final layout: use tetra_t6.sh (12 h) for that.
#   bash tetra_t5_quick.sh [total minutes]     (default 120)
H="$(cd "$(dirname "$0")" && pwd)"
export T4_P1GEN="${T4_P1GEN:-40}" T4_D2_MIN="${T4_D2_MIN:-55}" TETRA_RESERVE="${TETRA_RESERVE:-1200}" TETRA_JOINT_MIN="${TETRA_JOINT_MIN:-1500}"
exec bash "$H/tetra_t6.sh" "${1:-120}"
