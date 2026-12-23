# Troter

*Part of [Thee Reality of Things](https://github.com/Theerealityofthings). **Early and unfinished: the layout and the write-up will still change.***

A program that generates letter layouts. You would tell it which keyboard and which language, and it would work out where the letters go, which typing rules help, and which finger presses what.

The goal is the same as for the other projects: connecting people with the rest of the world, in any language and on any keyboard, and using technology in a way that promotes health.

**Status: early.** Today it knows one keyboard, [Tetra](https://github.com/Theerealityofthings/Tetra), and one language, English. It runs from a terminal and takes hours. The goal is any keyboard, any language, and an app that anyone can use.

| | Today | Goal |
|---|---|---|
| Keyboards | Tetra's row-stagger board | Any: column stagger, ordinary keyboards, one you draw, or one it suggests |
| Languages | English | Any |
| Your hands | One set of finger prices for everyone | Missing or sore fingers, your own comfort and weights |
| Typing rules | Magic, swaps, mirrored letters, word pairs, alternate fingers | You choose which to allow, and how many you want to learn |
| Use | A script in a terminal | An app |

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

![Full Troter EN, the best version so far](images/full-troter-en.png)

*The best so far, from a short test of version T18 on 22 December 2026. It uses 26 rules. "Full" means there is no limit on how many it may use, but each one still has to earn its place. The search is still running, and nobody has typed on it.*

| | Full Troter EN so far | Gallium |
|---|---|---|
| Rolls | 59.8% | 50.9% |
| Rolls that clearly save time | 85% of them | 76% of them |
| Same finger, one key between | 4.0% | 5.8% |
| Same finger twice | 0.85% | 0.93% |
| Redirects | 4.7% | **3.6%** |
| Rules to learn | 26 | **0** |

Counted on my board and scored with my own prices, so read it as progress and not as proof.

**[Read the full write-up](write-up/README.md)** for how Troter works, the measured costs, the comparison with six known layouts, and the reasons to doubt it.

## What is here

| Folder | What is in it |
|---|---|
| [`write-up/`](write-up/README.md) | The write-up for the AKL community |
| [`layouts/`](layouts/) | The best layout so far, and all the numbers behind the comparison |
| [`scorer/`](scorer/README.md) | Troter's own scorer: give it a board, a layout and a text. Every price is in one file |
| [`row-stagger/search/`](row-stagger/search/) | The search, version T20, set up for row-stagger boards. [How to run it](row-stagger/search/HOW_TO_RUN.txt), [what changed in each version](row-stagger/search/CHANGES.txt) |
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
- **The app**, with the settings in the table above.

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
