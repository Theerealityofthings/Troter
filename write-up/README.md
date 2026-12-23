# Troter: a program that searches for letters, rules and alternate fingers at the same time

*Draft for the AKL community, 22 December 2026. Not final. The search is still running, so the layout will change.*

## The short version

- **Troter is a program that generates keyboard layouts.** The goal is any keyboard and any language. So far it has worked on one of each.
- **Its first layout is in English, for Tetra, a keyboard that doesn't exist yet**: a small split board whose top and bottom rows sit half a key toward the pinky, so neighboring fingers can share keys. It is called **Full Troter EN**: "Full" because there is no limit on how many rules it may use, and EN for English.
- Troter picks the letters, the typing rules (Magic, adaptive swaps and others) and the fingering together. As far as I know, most layouts settle the letters first.
- The prices in the score come from public typing data where possible, mainly 41 million key presses by 32 people, most of them not on QWERTY.
- The best layout so far has more rolls and fewer same-finger skips than the six layouts I compare it with. It also has **more redirects than Gallium and Cure, and 26 rules to learn**.
- **Nobody has typed on it.** Everything below is calculated. By my estimate the speed gain over Gallium would be small, about one word per minute at 100.

![Full Troter EN, the best version so far](images/full-troter-en.png)

*Colors show the finger that normally presses each key. O and M appear twice, on a finger and on the other hand's thumb.*

I'd really like to hear where this is wrong.

## The board

![19 keys per half](images/key-plan.png)

- 16 finger keys and 3 thumb keys per hand. Keys are 17 × 15 mm, pinky and thumb keys 15 × 15 mm.
- The top and bottom rows both shift half a key toward the pinky. I also tested no shift, a quarter key and shifts toward the index, separately for each row and hand. Half and half ended up best or close to best.
- Each top and bottom key then lies between two fingers. The search may let either finger press it, which is **alternate fingering** ("alt-fingering").
- No combos in the usual sense, because waiting to see whether a second key arrives adds delay.

## The rules it can use

A rule changes what a key types, depending on what came just before. Each one is optional, and the search drops any that don't earn enough.

| Rule | What it does | Example from the current layout |
|---|---|---|
| Magic | One key whose letter depends on the last letter | After `a`, Magic types `l`. After most letters it repeats the last one |
| Two-letter Magic | Depends on the last two letters, and may type several | After `ha`, Magic types `ve` and the space |
| Adaptive swap | Two keys trade letters after a certain letter | After `u`, the O and E keys trade places |
| Three-key swap | Three keys trade places | After `s`, the O key types `r`, the R key types `p`, the P key types `o` |
| Two-letter swap | Two keys trade after two certain letters | After `wh`, E and T trade |
| Magic swap | Magic takes a letter, and that letter's key repeats | After `s`, Magic types `c` and X repeats |
| Mirrored letter | A second copy of a letter on the other hand's thumb | O and M |
| Word pair | Two keys pressed together at the start of a word type the whole word | `l` + `d` types `like` |
| Chiral swap | Two keys trade depending on which hand pressed last | Offered, not used right now |

Word pairs only use letter pairs that start fewer than 1 in 20,000 English words. The first letter appears at once and is already correct, so nothing is held back or erased.

I haven't seen another layout that combines alternate fingering with two-letter Magic and two-letter swaps, but I may well have missed one. Please tell me if you know it.

<details>
<summary>All 26 rules of the current layout</summary>

| Kind | Rules |
|---|---|
| Magic | after `a`: l · after Space: c · after `ha`: ve and a space |
| Magic swap | after `s`: Magic types c, X repeats |
| Swaps after one letter | after `i`: h and o · after `w`: h and u · after `y`: l and s · after `u`: o and e · after `e` or `n`: d and h · after Space: period and m |
| Three-key swaps | after `s`: O types r, R types p, P types o · after Space: B types i, I types r, R types b |
| Swaps after two letters | after Space `t`: o and s · after Space `a`: e and n · after `wh`: e and t · after `ca`: e and n · after `so`: h and m · after `us`: e and r · after `it`: g and h · after `on`: e and r |
| Word pairs | `l`+`d` like · `n`+`s` not · `f`+`j` from · `d`+`s` don't · `y`+`d` your |
| On Shift | `!` on the period, `:` on the comma |

The same swap after a second letter counts as less than a full rule. Mirrored letters and Shift symbols are not counted as rules.
</details>

## What typing costs, measured

I used TypeGG's public typing data from [tgg.akl.gg](https://tgg.akl.gg). It has 34 combinations of a typist and a layout with known fingering, from 32 people. 26 of them are not QWERTY. Every person counts equally.

The comparison is always between **the same three letters typed on different layouts**. That matters: common words are typed faster, so without it a layout that rolls common words would look better than it is.

| Movement | Time against switching hands, % of one key press (95% range) |
|---|---|
| Two fingers of one hand (a roll) | 24 faster (20 to 28) |
| Same finger twice | 44 slower (32 to 55) |
| Same finger with one key between | 14 slower (11 to 16) |
| Redirect, on top of the rolls in it | 19 slower (16 to 21) |
| Third key of a one-hand roll | 8 slower than the second (5 to 13) |
| Distance from the home key by itself | No clear effect |

Inward and outward rolls were equally fast. The roll advantage showed no trend between 70 and 221 words per minute.

### Not every roll helps

![Time saved by each kind of roll](images/roll-savings.png)

*Dots left of the line are faster than switching hands. Bars are 95% ranges.*

- Rolls on one row save time for every finger pair, most of all ring and middle, then middle and index.
- Pinky and ring two rows apart is clearly **slower** than switching hands. So is ring and middle two rows apart.
- In Full Troter EN, 85% of the roll steps are of a kind that clearly saves time and aren't part of a redirect. For Gallium and Cure it is 76%.

### Redirects cost more than their time

At first I only looked at time, and redirects seemed to hardly matter. Then I counted typos and stumbles too (a stumble is a press that takes over twice as long as usual), on 26 million letter presses from 27 of the typists:

| Movement | Time (95% range) | Typos (95% range) | Stumbles |
|---|---|---|---|
| Redirect | 20% slower (15 to 25) | 25% more (19 to 30) | 42% more |
| Same finger, one key between | 10% slower (6 to 13) | 20% more (14 to 27) | 16% more |
| Third key of a one-hand roll | 6% slower (2 to 10) | 19% more (11 to 26) | 37% more |
| Roll on one row | 25% faster (19 to 30) | 6% fewer (1 to 11) | No clear effect |

One typo costs about nine key presses. With that included, a redirect costs about 23% of a key press. The score charges that, and about twice as much once redirects pass 1.7% of key presses. Gallium has 1.6%. That second step is a choice for comfort, not a measurement.

## The score

Higher is better. One point is roughly 4% of a key press for every 100 presses. A same-finger pair costs 12 points per 1% when no other finger can take a key.

| Item | Points per 1% of presses | Where it comes from |
|---|---|---|
| Rolls, by finger pair and row | from +6.6 to −7.0 | TypeGG, smoothed where data is thin |
| Same finger twice, no rescue possible | −12, rising above 0.5% | TypeGG; the steps are judgment |
| Same finger twice, another finger takes one key | −1 and a reach cost | Judgment, checked against 10 typists |
| Same finger with one key between | −5, or about −3.5 in all when another finger could take one of the keys | TypeGG |
| Redirect | −5.7, then −12 above 1.7% | TypeGG with typos, then comfort |
| Redirect without the index finger | another −5, then −25 above 0.3% | TypeGG and comfort |
| Same key twice | −12 | TypeGG |
| Index or middle stretching sideways | −2.6, rising | 136M data plus comfort |
| Saved key presses | +2 | Judgment, set low on purpose |
| Each rule | −0.5 points in total, −0.2 for a repeated swap | Judgment |

It also has smaller costs for reach, pinky and ring curls, finger load, two-row jumps, thumb use and long one-hand runs. All of them are in [`prices.toml`](../scorer/prices.toml).

## The search

1. Start from earlier results and from random layouts.
2. Trade letters, always the best trade of two keys, until none helps, on the real key positions.
3. Offer over a thousand possible rules, chosen by how often they apply and how awkward the keys are.
4. Keep a rule only if it earns more than its price, and drop old ones that no longer do.
5. Move letters again around the new rules. Repeat.
6. Take the best few further, and swap ideas between them.

A separate keyboard simulator then takes the scored key presses and types the whole text back from the rules alone, to catch rules that would type the wrong thing. For the layouts on this page it made **0 mistakes in 6.9 million characters**.

**The text** for the search is 6.9 million characters: equal parts of web pages (iWeb samples), Reddit comments and MonkeyRacer quotes. Two other texts are kept out of the search, to check that a result isn't tuned to one kind of writing.

## Results so far

*These numbers are from search version T18. Versions T19 and T20 have different prices, so the scores below can't be compared with theirs. New results will replace them.*

![Full Troter EN so far against six others](images/layout-comparison.png)

| | Full Troter EN so far | Gallium | Cure | Eclipse | chog-v2 | Opal | Amber |
|---|---|---|---|---|---|---|---|
| Rolls (%) | **59.8** | 50.9 | 50.2 | 48.1 | 46.5 | 54.9 | 57.1 |
| Hand switches (%) | 33.3 | 43.5 | 43.6 | 44.1 | **46.4** | 33.7 | 34.0 |
| Redirects (%) | 4.7 | **3.6** | **3.6** | 4.9 | 4.3 | 6.9 | 6.0 |
| Redirects without the index (%) | 0.67 | 0.48 | 0.50 | 0.31 | **0.20** | 0.28 | 0.84 |
| Same finger twice (%) | 0.85 | 0.93 | 1.15 | 1.24 | **0.48** | 1.86 | 1.28 |
| Same finger, one key between (%) | **4.0** | 5.8 | 5.8 | 7.1 | 5.1 | 5.6 | 5.6 |
| Sideways stretches (%) | 1.8 | 1.6 | 1.7 | 3.1 | **1.1** | 2.0 | 1.5 |
| Two-row jumps on one hand (%) | **0.6** | 1.2 | 1.1 | 2.0 | 1.8 | 2.4 | 3.0 |
| Letters on the home row (%) | **63** | 59 | 59 | 56 | 57 | 56 | 58 |
| Same key twice (%) | 0.22 | **0.03** | **0.03** | **0.03** | 0.63 | 0.14 | 0.05 |
| Key presses done by thumbs (%) | 23 | 22 | 22 | 22 | 25 | 20 | 32 |
| Rules to learn | 26 | **0** | **0** | **0** | 11 | 13 | 13 |

*Best value of each row in bold. Same-finger numbers are the usual ones, before alternate fingering. With it, almost all of its same-finger pairs could be rescued, on paper. Shares are of letter pairs or triples; thumbs are left out except in their own row. Gallium, Cure and Eclipse get a Magic key that repeats the last letter, as mine does after most letters, so they rarely press a key twice.*

*Cure has three swaps in this comparison, which its author designed and I count as 3 rules in the score.*

### Does it hold up on other texts?

| Text | Used in the search? | Full Troter EN so far | Next best of ours (T17) | Gallium | Cure |
|---|---|---|---|---|---|
| Web pages | Partly | **23.7** | 20.4 | −14.0 | −17.4 |
| Reddit | Partly | **26.2** | 23.9 | −15.0 | −15.7 |
| MonkeyRacer | Yes | **25.0** | 21.2 | −21.7 | −19.2 |
| Keyboard community chat | **No** | **19.4** | 17.6 | −19.2 | −16.9 |
| TypeGG quotes | **No** | **22.4** | 18.1 | −18.7 | −18.6 |

For scale, QWERTY scores about −214 on this board and Colemak-DH about −78. The current layout came first on all five texts, including the two it had never seen. The score is mine, though, so this only shows that the result is stable. It doesn't prove the layout is better.

If the points are taken as time, the whole gap to Gallium is worth about 2% of typing time, and part of that is comfort, not speed. Rolls and redirects alone come to roughly one word per minute at 100.

### What is running now

- **Version T19** was running on 22 December. It prices redirects with their typos.
- **Version T20** comes next, with Troter's own scorer. In a nine-minute test, redirects came down to 1.70% of all key presses, counted in every group of three keys. The layout above has 1.94% that way, and Gallium 1.57%.

## What I got wrong along the way

- **Alternate fingers were too cheap.** The search put common letters on one finger and counted on the neighbor to rescue it. Rescues now have a price.
- **Too many rules.** One result had 133. When each rule had to earn its place, 27 were left.
- **Rolls were worth nothing.** The QWERTY-only data I used first couldn't separate rolls from hand switches. The TypeGG data could.
- **One price for all rolls** paid the search for bad ones, such as pinky and ring two rows apart.
- **I trusted a cutoff I didn't know about.** The analyzer I built on counts only the 2,000 most common groups of three keys. That's a sensible shortcut for comparing finished layouts. A search will find the gap, though: it moved redirects into rarer words, where they weren't counted. A fifth to a third of my layouts' redirects were hidden that way. Troter now has its own scorer that counts all of them.
- **Bugs.** Two rules could claim the same key press. Words in capitals came out wrong. A key could get lost between stages. The typing check exists because of these.

## Reasons to doubt this

1. **No one has typed on it**, and the board hasn't been built.
2. **The comparison favors my layout.** All layouts are scored on my board, with my prices, and mine was searched for exactly that. The others were made for other boards, other fingering and other goals. chog-v2's combos and one of Amber's are left out, because my board doesn't use them.
3. **26 rules are a lot to learn.** Some change what a home key types. The score charges for that, but the price is a guess.
4. **Alternate fingering is assumed.** The score picks the better finger every time. People won't.
5. **The timing data is limited**: 32 volunteers, many of them fast, on ordinary keyboards. The site works out the fingering itself.
6. **Speed isn't comfort.** Several prices are my judgment about comfort, and I've marked them.
7. **One board, one language.** Troter hasn't been tried on another keyboard or on anything but English, so I can't say yet how well it generalizes.

## How you could help

- Tell me about earlier work I should know about or credit.
- Check a price in the score that looks wrong to you, especially redirects, alternate fingers and rules.
- How do redirects feel to you, compared with same-finger skips?
- How many rules have you managed to learn, and which kinds stuck?

## Reproduce it

Everything is in [`row-stagger/search/`](../row-stagger/search/), with [instructions](../row-stagger/search/HOW_TO_RUN.txt). You need Python 3.11 or newer, gcc and your own text file. The layout is saved as [`full-troter-en.json`](../layouts/full-troter-en.json). The texts and typing data aren't included, because they belong to others.

## Thanks and sources

- [mana2](https://codeberg.org/Zakkkk/mana2) and its contributors: the analyzer and optimizer underneath every version up to T19. The scorer in use now follows its measures and was checked against it.
- [akl.gg](https://akl.gg/) and the authors of Gallium, Cure (deeroh), Eclipse (duodeath), chog-v2 (lenchog), Opal (zak.7) and Amber (nathrema).
- TypeGG typing data, [tgg.akl.gg](https://tgg.akl.gg), CC0.
- 136M Keystrokes: Dhakal, Feit, Kristensson and Oulasvirta, [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220), CHI 2018.
- How We Type: Feit, Weir and Oulasvirta, [How We Type: Movement Strategies and Performance in Everyday Typing](https://doi.org/10.1145/2858036.2858233), CHI 2016.
- [Apsu's Alt project](https://github.com/Apsu/alt) on alternate fingering, and [Ikcelaks](https://github.com/Ikcelaks) for Magic Sturdy and Sequence Transform.
- The layout makers whose guides shaped the first version: Apsu, Alan Reiser (Hands Down), Semi (genkey), Pascal Getreuer and layouts.wiki. [Notes and links](../docs/how-layout-designers-work.md)

The search code and analysis were written with help from Claude, an AI model by Anthropic.
