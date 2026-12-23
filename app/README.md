# The page

The first version of Troter's interface. It runs in a browser, on a phone too, and nothing you type leaves the page.

```
python3 start.py
```

| It can | Not yet |
|---|---|
| Show a layout, and score it again after every change | Other keyboards |
| Trade and lock keys | Languages other than English |
| Show which keys two fingers share, in both colors, and how often | |
| Generate a layout with 0 to 40 rules, in 10 seconds to 10 minutes | Missing fingers |
| Change what matters: same finger, redirects, rolls and more | Every kind of rule the full search knows |
| Show how a word is typed, and what each rule earns | Typing on it |
| Compare with known layouts, and use your own text | |

| File | What it is |
|---|---|
| `index.html` | The page |
| `engine.js`, `web.c`, `troter.wasm` | The same scorer as in [`scorer/`](../scorer/), for browsers |
| `worker.js` | The generator, a small version of [the full search](../row-stagger/search/) |
| `build.py` | Makes `troter.wasm` and `data.json` again after a change to the scorer, its prices or the layouts |
| `test.mjs` | Checks that the page gives the same scores as `troter.py` |
| `english.txt` | 400,000 characters from three public-domain books: *The Wisdom of Father Brown* and *The Man Who Was Thursday* by G. K. Chesterton, and *Alice's Adventures in Wonderland*. From Project Gutenberg, by way of NLTK |

The shares come from one finger choice for every press of the text, by the same prices that choose fingers in the score. They change nothing in the score itself.

Scores here differ from those in the write-up, because the text is different.
