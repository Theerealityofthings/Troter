# Results of the search runs

One folder per run. `summary.txt` is for reading, and the `.json` files hold the layouts themselves. In a layout's rows, `<`, `>`, `|` and `&` mark places with no key.

**Scores can only be compared within one version.** The prices behind them changed almost every time.

| Folder | What it is |
|---|---|
| `T3` to `T8` | Runs from 20 and 21 December. Several staggers, then one board |
| `t9c_1222-0121` | Stopped early, best part-way layouts |
| `t11_1222-0325`, `t11_candidates` | A full overnight run. `winner_minmax_regret.json` is the layout that did best on its worst text |
| `t12_…`, `t13_…`, `t14_…`, `t15_…` | Stopped early when better prices or rules were ready |
| `t17_1222-1524_running` | A snapshot at 18:14 on 22 December, in the second of three stages |
| `t18_1222-1813_stopped` | T18's layouts when it was stopped, 46% into its first stage |
| `t20_1222-2030_stopped` | T20 when it was stopped, early in its second stage. The last version with mirrored letters |
| `t21_1222-2148_stopped`, `t22_1222-2206_stopped` | Stopped after about 20 and 10 minutes, when a better version was ready. The best part-way layouts |
| `t23_1222-2218_running` | A snapshot of T23 at 22:26 on 22 December, in its first stage. `T22_T20_T19_T18_test.json` is the layout on the front page |
| `t24_1222-2302_stopped` | T24, stopped after about 28 minutes, when T25 was ready. Two of its best part-way layouts |
| `t26_1223-0037` | T26, a night of separate rounds. The summary of its best layouts |
| `t27_1223-1110` | T27's first round |
| `t29_1223-1251` | T29, eight rounds. `best.json` is its best layout |
| `t30_1223-1740_stopped` | T30, the test of the prices, stopped after three rounds. `T30_ratios.txt` lays the rounds side by side |
| `t31_1223-1856` | T31: every price family at half and at double. `T31_ratios.txt` lays the 14 rounds side by side |
| `t32_1223-2232` | T32: finer steps for three prices. `T32_ratios.txt` lays the 27 rounds side by side |
| `t33_1224-1103` | T33: the four kinds of text, each by itself and together. Stopped after 7 of 10 rounds |
| `*_test` | Short tests before a full run |

T10 and T16 were tested but never run in full. T28 was stopped when T29 was ready. T34 and T35 tried other boards and aren't written up yet. The best layout so far is [`t35-best.json`](../../layouts/t35-best.json).
