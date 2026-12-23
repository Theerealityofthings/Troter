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
| `*_test` | Short tests before a full run. `t18_test` holds the layout shown on the front page, `t20_test` the first one with Troter's own scorer |

T10 and T16 were tested but never run in full.
