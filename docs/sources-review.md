# What other people's work says about Troter's logic

Read on 23 December 2026 for the question: are Troter's prices and its way of choosing them as good as they can be? Each source is marked with how much of it I read.

## The short version

1. Nobody has measured ideal ratios between layout statistics. Every analyzer's weights are its author's judgment, and several authors say so.
2. Troter's ratio of same finger to one-key-between (about 7 to 1 at the T29 best) matches Oxeylyzer's default. Its redirect price is about a third of Oxeylyzer's, until the wall at 1.4%.
3. Measured data from two independent sources says one-key-between deserves more weight than the usual half of same finger, and that redirects are too varied for one price.
4. The one study that measured comfort directly (Engram) found speed a poor stand-in for comfort. In its data, same finger is not specially disliked; two-row jumps, pinky keys and the bottom row are.
5. Layouts with adaptive swaps in the community use 4 to 9 rules. The T29 best has 18. The stated learning problem is the rarely used side of a swap.
6. Research on keyboards treats learnability as its own goal, beside performance, and looks at the whole set of best trade-offs instead of fixing weights first.

## Analyzer weights, read from their own files

| Tool | Same finger | One key between | Redirect | Bad redirect | Roll | Note |
|---|---|---|---|---|---|---|
| Oxeylyzer (`config.toml`) | −7.0 | −1.0 | −3.4 | −4.9 | +2.5 in, +2.4 out | alternation +0.4, one-hand +0.9 |
| Genkey (`config.toml`) | 1.0 | 0.5 | 0 | 0 | 0 | trigram scoring is off by default |
| Troter, measured typing time | 12 | 3.5 | 5 | +4 on top | 6 same row | points per 1% of presses |
| Troter T29, at its best layout | about 37 | 5 | 5.7, then 18 above 1.4% | 5, then 25 above 0.2% | 4.3 to 6.6 | |

Ratios with one-key-between as 1: Oxeylyzer 7 : 3.4 (same finger : redirect), measured time 3.4 : 1.4, T29 7.4 : 1.1.

Finger strength weights are nearly the same in both tools: pinky 1.4 to 1.5, ring 3.6, middle 4.8, index 5.5. Genkey calls them keys per second.

keyboard_layout_optimizer (from ArneBab's scripts for the Neo layouts) has two ideas Troter lacks: an "irregularity" cost for trigrams whose both halves are bad, and a cost for staying on a hand after a key that pulled it off the home position.

Sources: the repositories [o-x-e-y/oxeylyzer](https://github.com/o-x-e-y/oxeylyzer), [semilin/genkey](https://github.com/semilin/genkey), [dariogoetz/keyboard_layout_optimizer](https://github.com/dariogoetz/keyboard_layout_optimizer). Config files read in full.

## Measured typing speed, other than ours

**Trialyzer** ([samuelxyz/trialyzer](https://github.com/samuelxyz/trialyzer), README read in full). One person measured their own speed on a few thousand three-key sequences.

- Rolls of two keys with one on the other hand are faster than full alternation.
- Redirects vary a lot: the fastest beat most rolls, the slowest are worse than same finger. One price for all redirects is wrong.
- Same finger with one key between is faster than same finger twice, but not twice as fast. It is the worst kind of sequence that has no consecutive same-finger press, and on Colemak it costs more total time than redirects do.
- The author's own doubt: speed is objective, but is it a good guide to comfort?

**136M Keystrokes** ([Dhakal 2018](https://doi.org/10.1145/3173574.3174220), abstract and my own analysis of the data). Pairs typed by different hands or fingers predict speed better than letter repetitions; pressing the next key before releasing the last is common.

**One typist, 1999** ([Shieh & Lin 1999](https://doi.org/10.2466/pms.1999.88.1.113), not read in full). Six weeks each on QWERTY and Dvorak; key times depended most on letter-pair frequency, consecutive use of the same hand or finger, and which finger. The same method as Troter's cost measurement, with one person.

The Engram project's note on such data: timing from QWERTY typists carries years of QWERTY practice. Troter's table has a separate column for typists not on QWERTY, which mostly answers this.

## Comfort measured directly: the Engram Study

[Klein 2026](https://doi.org/10.1080/10447318.2026.2665409) (not read in full: the publisher's page and the author's copy would not open). Read in full: the project's repositories, its analysis notes, and one data file.

- Method: people typed two key pairs and chose the one they preferred; a preference model turns choices into comfort scores; layouts are then searched for the best trade-offs across separate objectives (key preference, row separation, same row, same finger, outside columns, three-key order), with no fixed weights.
- Its stated conclusion: typing speed is a poor proxy for comfort.

My own analysis of its file `processed_bigram_data.csv` (61 participants, 4,490 choices, left hand, ordinary keyboard):

| Kind of pair (against two fingers on one row) | Chosen less often, logit | 95% range |
|---|---|---|
| Two fingers, 1 row apart | −0.73 | −1.07 to −0.41 |
| Two fingers, 2 rows apart | −1.33 | −1.70 to −0.97 |
| Same finger, 1 row apart | −0.56 | −0.99 to −0.25 |
| Same finger, 2 rows apart | −1.49 | −2.05 to −0.93 |
| Each pinky key | −0.91 | −1.11 to −0.74 |
| Each ring key | −0.54 | −0.70 to −0.37 |
| Each top-row key | −0.34 | −0.52 to −0.17 |
| Each bottom-row key | −0.94 | −1.16 to −0.76 |

- The faster pair was chosen 68% of the time. Kind of pair alone predicts 72%, both together 74%.
- With speed in the model, each 100 ms slower counts −0.60, and a same-finger pair one row apart is still disliked as much as 68 ms more (5 to 139), on top of its own 38 ms.
- Same-key pairs were only compared with each other, so the file says nothing on same key against same finger.
- Limits: pairs typed alone and repeated, QWERTY typists, one hand, an ordinary staggered keyboard, and noisy timing, which inflates the part not explained by speed.

## Rules: magic keys and adaptive swaps

**Adaptive swaps post** ([personal-site-crt.pages.dev, May 2026](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/), a summary of the page read).

- A swap should use an uncommon pair as its fixer, and the swapped-in side must make good three-key sequences. A swap can create a new same-finger pair elsewhere.
- Rule counts in published sets: Gallium 4 (lite) or 8, Sturdy 5 or 7, Vylet 9, Whirl 5. Rules are listed by falling return, and nobody is told to take them all.
- Learning: the good side is picked up quickly. The rare side, the pair you now type differently, takes longer, because it does not come up often enough to practice.
- No measurements, by the author's own account.

**Magic Sturdy** ([Ikcelaks/keyboard_layouts](https://github.com/Ikcelaks/keyboard_layouts), search excerpt only): the repeat key doubles as a second magic key after letters that are rarely doubled.

## Guides by layout designers

**Semilin, "What makes a keyboard layout good?"** (a summary of the page read): layouts are for comfort, not speed; same finger is among the most important metrics; inward against outward rolls is preference; finger loads are mostly preference; results depend on the text used.

**Getreuer's guide** (a summary of the page read): no consensus on the best layout; the usual metrics are only rough stand-ins, and a faithful model would need a model of the hand; redirects and rolls usually trade off; a new layout takes at least a couple of months of daily practice; the real test is how it feels in use.

**Hands Down** (search excerpts): same finger takes priority over rolling; very low same finger tends to load ring and pinky.

## Research on keyboard optimization

- **Best trade-offs instead of weights.** [Dunlop & Levine 2012](https://doi.org/10.1145/2207676.2208659) (not read in full) optimized touchscreen layouts on three goals at once: speed, spell-check quality, and familiarity. A gesture-keyboard project found 1,725 best-trade-off layouts among more than 900,000.
- **Learnability as a goal of its own.** [Bi & Zhai 2016](https://doi.org/10.1145/2858036.2858421) (not read in full) note that no optimized touchscreen layout was adopted, mainly because of the learning curve, and limited their layout to one key swap from QWERTY.
- **Weighted ergonomic criteria.** The ant-colony papers of 2003 (Eggers and others; Wagner, Yannou and Kehl) and the papers that follow them score layouts by a weighted sum of heuristic criteria such as finger load, hand alternation, same finger and hit direction. I could read only their abstracts, so I can't give their weights.
- **How fingers move in typing.** [Soechting & Flanders 1992](https://doi.org/10.1152/jn.1992.67.5.1275) (not read in full) found typing movements are carried out mostly one letter after another.

## What this suggests for Troter

1. **Rules.** Offer a Lite result with 8 rules or fewer beside Full. Consider pricing a rule by how seldom its odd side comes up, since that is what makes it hard to learn.
2. **Redirects.** Drop the wall. Price the bad kinds more and the good kinds less, since the measured spread is wide.
3. **One key between.** Keep it at or above its measured price. Two measured sources say the usual half weight is too low.
4. **Comfort.** Test a higher price for pinky keys, the bottom row and two-row jumps.
5. **Preferences that are not ours to fix.** Roll direction and finger loads should be the typist's settings, as Troter already plans.
6. **Trade-off view.** Show the set of layouts no other layout beats on every statistic, with the number of rules as one of the statistics.
7. **Bad things in a row.** Consider a cost for sequences where both halves are bad.

## Not read

- The Engram Study's full text (two addresses refused).
- The Keyboard layouts doc (the page loaded without its text).
- The full texts of the papers marked above.
