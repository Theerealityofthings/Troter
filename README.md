# Troter

*Part of [Thee Reality of Things](https://github.com/Theerealityofthings). **Early and unfinished: the layout and the write-up will still change.***

A program that generates letter layouts. You would tell it which keyboard and which language, and it would work out where the letters go, which typing rules help, and which finger presses what.

It's also to connect people with the rest of the world. It's making it so you can use technology in a health promoting way.

**Status: early.** Today it knows one keyboard, [Tetra](https://github.com/Theerealityofthings/Tetra), and one language, English. The full search runs from a terminal and takes hours. [A first page](app/) does a smaller version in the browser. The goal is any keyboard, any language, and an app that anyone can use.

| | Today | Goal |
|---|---|---|
| Keyboards | Tetra's row-stagger board | Any: column stagger, ordinary keyboards, one you draw, or one it suggests |
| Languages | English | Any |
| Your hands | One set of finger prices for everyone | Missing or sore fingers, your own comfort and weights |
| Typing rules | Magic, swaps, word pairs, alternate fingers, a letter on a thumb | You choose which to allow, and how many you want to learn |
| Use | A script in a terminal, and a first version of a page | An app |

## How layouts are named

**Setting + Troter + keyboard + language code**, using only the parts that make the layout different. The language is always there, as its two-letter code: EN, FR, DE and so on. With no keyboard in the name, the layout is for Tetra.

| Name | What it would be |
|---|---|
| **Full Troter EN** | No limit on rules, for Tetra, in English. The one being searched now |
| Troter Col EN | For column-stagger keyboards *(planned)* |
| Lite Troter EN | Only a few rules, so it is quicker to learn *(example)* |
| Full Troter FR | The same settings as Full, in French *(example)* |

With both a setting and a keyboard, it would be Full Troter Col EN.

## The first layout: Full Troter EN

![Full Troter EN so far: the keys and all 28 rules](images/full-troter-en.png)

*The best so far on 22 December 2026, from search versions T22 and T23. "Full" means there is no limit on how many rules it may use, but each one still has to earn its place. A new search is running, and nobody has typed on it.*

**Newer result (23 December).** Search version T29 found a layout that fixes what was wrong with the one in the picture. It is the best so far, and the picture and the comparison below still show the 22 December layout until I redraw them.

```
  p l m d y    f b u o -
q n r t s g    x h e a i ,
  z j k c v    . ' " : ?
```

Thumbs: left Backspace, Space, Enter. Right Shift, Magic, W. It uses 18 rules instead of 28 ([`layouts/t29-best.json`](layouts/t29-best.json), [all rules as text](write-up/README.md#newer-the-best-of-t29)).

| On the search text, with T29's prices | T29's best | Gallium | chog-v2 |
|---|---|---|---|
| Same finger twice, counted the usual way | 0.28% | 0.55% | 0.26% |
| Redirects | 1.40% | 1.57% | 1.59% |
| Scissors | 0.95% | 1.64% | 1.75% |
| Sideways stretches | 1.10% | 1.98% | 0.49% |
| Same finger with one key between | 1.10% | 0.83% | 0.97% |

Over six texts it averages 0.17 points, against -21.4 for the layout in the picture, -37.2 for Gallium and -58.6 for chog-v2, and it is the best of those four on four of the six. Those points come from my own scorer and prices, so the percentages are the fairer comparison. Its weak spots are the same finger with one key between, and the 18 rules somebody has to learn. Nobody has typed on it.

**What I'm working on now.** Which prices decide the layout, and what a rule should cost. Three short runs on 23 December (T30 to T32) changed one price at a time: the same finger twice, redirects and the price of a rule decide which layout wins, and the others hardly move it. [What they showed](write-up/README.md#what-the-prices-are-worth-t30-to-t32).

It isn't the layout with the very highest score. That one has 37 rules and drops from 29.2 to 15.0 points on a text it had never seen. This one has 28 rules and holds up best over six texts.

### The full comparison

![Every statistic for nine layouts, side by side](images/full-comparison.png)

*Higher scores are better. Everything is counted on my board and scored with my own prices from version T23 ([`prices-t23.toml`](layouts/prices-t23.toml)), so read it as progress and not as proof. The same numbers are in [`comparison.json`](layouts/comparison.json).*

**[Read the full write-up](write-up/README.md)** for how Troter works, what typing really costs, every version of the search, what didn't work, and the reasons to doubt it.

## What is here

| Folder | What is in it |
|---|---|
| [`app/`](app/README.md) | The first version of the interface: change a layout, generate one, compare. Start it with `python3 app/start.py` |
| [`docs/how-to-make-a-layout.md`](docs/how-to-make-a-layout.md) | **Everything I learned about making a layout**, with every source: data, movements, rules, searching, checking and ergonomics |
| [`docs/sources-review.md`](docs/sources-review.md) | What other people's analyzers charge and what the studies say, read against my own prices |
| [`write-up/`](write-up/README.md) | The full write-up: everything I tried, measured and got wrong |
| [`layouts/`](layouts/) | The best layout so far (`t29-best.json`), the 22 December layout, the price lists, and the numbers behind the comparison |
| [`scorer/`](scorer/README.md) | Troter's own scorer: give it a board, a layout and a text. Every price is in one file |
| [`row-stagger/search/`](row-stagger/search/) | The search, version T32, set up for row-stagger boards. [How to run it](row-stagger/search/HOW_TO_RUN.txt), [what changed in each version](row-stagger/search/CHANGES.txt) |
| [`row-stagger/results/`](row-stagger/results/README.md) | Summaries and best layouts of every run |
| [`typing-data/`](typing-data/README.md) | What typing movements really cost, measured from public data |
| [`docs/`](docs/) | [How experienced layout designers work](docs/how-layout-designers-work.md), and [Troter's history](docs/history.md) |
| [`tests/`](tests/README.md) | Checks of the scorer, one of them against mana2 |

## How Tetra's stagger was chosen

Before the letters, I compared ways to shift the rows. Darker green is better:

![49 row stagger combinations](images/stagger-49-combinations.png)

*An early quick comparison from 19 December, with older prices. Later versions compared 81 combinations with separate left and right hands. Half a key toward the pinky, on both rows, did best or close to best, and it is the simplest to build.*

## Still to come

- **Column-stagger keyboards**, then ordinary ones and other sizes.
- **Other languages.** That needs text in each language, and support for accents and other alphabets.
- **The app**, with the settings in the table above. The first page knows one keyboard and one language.

The [roadmap](ROADMAP.md) has the full list.

The code also mentions a layout called Trot. That is a different thing, kept there as a benchmark.

## What is left out on purpose

The texts that layouts are scored on, and the typing data. They belong to other people. [Where to get them](typing-data/README.md)

## Credits

- [mana2](https://codeberg.org/Zakkkk/mana2) by the Mana2 contributors: the layout analyzer my searches were built on up to version T19. Troter's scorer follows its measures and is checked against it. MIT license ([notice](tests/against-mana2/LICENSE-mana2.txt)). Keep that notice with the files in `tests/against-mana2/patch/`.
- TypeGG typing data ([tgg.akl.gg](https://tgg.akl.gg), CC0), 136M Keystrokes (Dhakal et al. 2018) and How We Type (Feit et al. 2016): the typing times. 136M Keystrokes is for research and non-commercial use, with attribution. Check How We Type's license on its Zenodo record.
- [Apsu/alt](https://github.com/Apsu/alt): earlier work on alternate fingering. [Ikcelaks](https://github.com/Ikcelaks): Magic Sturdy and QMK Sequence Transform.
- The authors of Gallium, Cure, Eclipse, chog-v2, Opal and Amber, the layouts I compare against.

The code and analysis are by Yves Glavtcheff with help from Claude, an AI model by Anthropic.
