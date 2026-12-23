# Tests

| Test | What it checks |
|---|---|
| `python3 test_scorer.py` | Small examples worked out by hand: rules, prices, counts. Takes a second |
| `against-mana2/compare_tables.py` | Every key, pair, skip and group of three on random layouts, against the changed mana2 that searches up to T19 used |

The search also has its own check. After each search a separate simulator takes the key presses and types the whole text back from the rules alone (`row-stagger/search/verify.py`).

## Against mana2

You need Go and a copy of [mana2](https://codeberg.org/Zakkkk/mana2).

```
cp -r mana2 build && cp -r against-mana2/patch/. build/
(cd build && go build -o dump ./cmd/dump)
python3 against-mana2/compare_tables.py build
```

`prices-t19.toml` holds T19's prices, because that is what the patch has.

**Results on 22 December 2026**

- 20 layouts and 12 other thumb orders and staggers: **0 of 15.9 million values differ**.
- 160 rule sets, 1.5 million characters each: the same key presses every time.
- Total scores of 20 layouts, with only the 2,000 most common groups counted: 18 agree within 0.01 points, the others within 0.12. Those two have groups that tie for the last place among the 2,000, and mana2 may take either.
- Trading letters from 16 starting points: the same result or one within 0.13 points, about six times faster.

`patch/` is based on mana2 and keeps its MIT license (`LICENSE-mana2.txt`). `random_rules_check_t15.py` is an older check, kept for the record. It needs files from that version.
