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
| Show how a word is typed, and what each rule earns | Word pairs while typing |
| Compare with known layouts, and use your own text | |
| Let you type on a layout: your keyboard becomes the layout, with its rules, and it times every kind of press | |

| File | What it is |
|---|---|
| `index.html` | The page |
| `engine.js`, `web.c`, `troter.wasm` | The same scorer as in [`scorer/`](../scorer/), for browsers |
| `type.html`, `keys.js` | Typing on a layout. `keys.js` is a working keyboard that knows only the layout's rules |
| `worker.js` | The generator, a small version of [the full search](../row-stagger/search/) |
| `build.py` | Makes `troter.wasm` and `data.json` again after a change to the scorer, its prices or the layouts |
| `test.mjs` | Checks that the page gives the same scores as `troter.py`, and that `keys.js` types the whole built-in text back without a mistake |
| `english.txt` | 400,000 characters from three public-domain books: *The Wisdom of Father Brown* and *The Man Who Was Thursday* by G. K. Chesterton, and *Alice's Adventures in Wonderland*. From Project Gutenberg, by way of NLTK |

The shares come from one finger choice for every press of the text, by the same prices that choose fingers in the score. They change nothing in the score itself.

Scores here differ from those in the write-up, because the text is different.

## Typing on it

Open "Type on it" at the top of the page. Your fingers rest where they would on Tetra: Caps Lock, A, S, D, F and G on the left, H to the apostrophe key on the right. It starts with eight letters and adds the others when you choose. Keys that a rule changes light up while the rule holds, so you can see what they would type now.

An ordinary keyboard has no three keys under each thumb. Magic and the thumb letter start on the two Alt keys, and every key can be moved. So speeds from it say something about the letters and the rules, and little about Tetra's thumbs.

"Save my typing as a file" keeps every timed press: the layout, the key, what it typed, the rule, the kind of movement and the milliseconds. Nothing is sent anywhere.
