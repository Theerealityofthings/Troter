# Troter's scorer

It takes a keyboard, a layout with its typing rules, and a text. It works out every key press, which finger makes it, and what all of it costs.

```
python3 troter.py boards/tetra.json ../layouts/t35-best.json your_text.txt
```

It is the scorer of search version T33, with its prices. For older prices, add a price file at the end, for example `../layouts/prices-t23.toml`. The counting itself changed a little since then, so older scores come out close but not equal.

It needs Python 3.11 or newer and gcc. The fast part (`troter.c`) is built by itself the first time.

| File | What it is |
|---|---|
| [`prices.toml`](prices.toml) | Every price, with where it comes from. Change a number and run it again |
| [`boards/tetra.json`](boards/tetra.json) | A keyboard: where each key is, which finger presses it, and which others can reach it |
| [`troter.py`](troter.py) | Reads all of that and prints the result. Can be used from other Python programs |
| [`troter.c`](troter.c) | The work itself: typing the text, choosing fingers, counting, and trading letters |

## How it works

1. **Type the text.** Capitals become Shift, or Shift and another key if the layout says so, and Magic, swaps, second keys for a letter and word pairs do what the layout says. Scores are about the keys that get pressed, not the letters in the text.
2. **Choose the fingers.** Some keys can be reached by two or three fingers. For each pair or group of three keys it takes the cheapest, by the same prices as the score.
3. **Count.** Every key, every pair, every two keys with one between, and every group of three.
4. **Add up the prices.** The result says how many points each kind of movement cost or earned.

One point is about 4% of a key press for every 100 presses. Higher is better, and scores only compare within one version of the prices.

## Where it comes from

Up to version T19 the searches used a changed copy of [mana2](https://codeberg.org/Zakkkk/mana2) (MIT license). This program was written from scratch, but it follows mana2's measures: how a stretch, a scissor and a same-finger pair are rated. Before the switch it was checked to give the same values ([how](../tests/README.md)). Mana2 is still the outside check.

Since then it differs in these ways:

- It counts every group of three keys. Mana2 keeps the 2,000 most common ones, a setting I had never changed.
- It knows which finger just typed a mirrored letter, also when the next key is a mirrored letter too.
- The steps in the redirect prices are set for the full count.
- Thumbs count together with the fingers of their hand. These prices were measured around Space ([how](../typing-data/README.md)), and Magic, Shift and Enter use the same ones.
- A neighbor can't take a key while that key's own finger still rests on it.
- A rule costs more if it seldom comes up, if one side of it comes up just often enough to trip over, or if three keys change places.

## Limits

- The finger choice assumes the best finger every time. People won't always do that.
- A board file has to be written by hand for now, and only Tetra's exists. Rows and columns of other shapes haven't been tried.
- English letters and common punctuation only.
- The prices come from volunteers on ordinary keyboards, and some are judgment. `prices.toml` says which.
- A better score doesn't have to mean faster typing. [I checked](../write-up/README.md#does-the-score-say-how-fast-people-type).
