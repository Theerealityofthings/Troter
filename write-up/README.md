# Troter: the full write-up

*By Yves Glavtcheff, last updated 24 December 2026. Not final: the search is still running, so the layout will change.*

## The short version

**Troter is a program that generates keyboard layouts.** It picks the letters, the typing rules and the fingering together. The goal is any keyboard and any language. So far it has worked on one of each: English, for Tetra, a split keyboard that doesn't exist yet.

- The prices in its score come mostly from public typing data, mainly 41 million key presses by 32 people.
- The best layout so far has as few same-finger pairs as chog-v2, fewer redirects than Gallium and Cure, and more rolls than all three. The price is **14 rules to learn**.
- It keeps its lead on text the search never saw. The score is my own, though, so that says little about real typing.
- So I checked the score against real typing times. **Only part of it is about speed.** The rest is my own judgment about comfort.
- **Nobody has typed on any of it.** Everything here is calculated, and by my estimate the speed gain over Gallium would be about 1%.

If you want to make a layout yourself, start with [everything I learned about it](../docs/how-to-make-a-layout.md).

I'd really like to hear where this is wrong, and about earlier work I should know or credit.

## How it started

Troter began on 18 December 2026 as a search for one thing: the letters for Tetra, a small split keyboard I'm designing. Up to version T19 it ran on a changed copy of mana2, a layout analyzer from the AKL (alternative keyboard layouts) community. It has since become a program of its own, meant for any keyboard and any language.

| Date | What happened |
| --- | --- |
| 18 Dec | First letter search. Tetra moves to row stagger and 17 × 15 mm keys |
| 19 Dec | Up to 49 ways to shift the rows compared. Studied how experienced designers work |
| 20 Dec | 81 left and right combinations compared. Three thumb keys in a straight row, and an extra pinky key. Versions T3 to T5 |
| 21 Dec | Half-key stagger settled for both rows. First costs from real typing data. Versions T5 to T8 |
| 22 Dec | Versions T9 to T23 in one day: measured rolls, redirects, typos and thumbs, a price for every rule, and Troter's own scorer. Then T24 and T25: capitals beside Shift, and much higher prices for same finger twice |
| 23 Dec | Versions T26 to T32: what each price does to the layout |
| 24 Dec | T33: rules priced by how hard they are to live with, and four kinds of text in equal parts. The score checked against real typing |

The idea behind it hasn't changed: search the letters, the typing rules and the fingering **together**. As far as I know, most layouts settle the letters first and add rules later.

## The board

Tetra has 19 keys per half: 16 for the fingers and 3 for the thumb. Nothing has been built yet.

- Keys are 17 × 15 mm. Pinky and thumb keys are 15 × 15 mm.
- The top and bottom rows both shift half a key toward the pinky.
- Each pinky has one extra key on the home row.
- The three thumb keys sit in a straight row under the bottom row.
- No combos in the usual sense, because waiting to see whether a second key arrives adds delay.

![The 19 keys on each half of Tetra](images/key-plan.png)

### Why half a key

With half a key of shift, each top and bottom key lies between two fingers, and either one can press it. That is **alternate fingering**: when one finger would have to press twice in a row, its neighbor can take one of the keys.

| Test | What I compared | What it showed |
| --- | --- | --- |
| 19 Dec | Up to 49 pairs of top and bottom shifts, toward the pinky and toward the index | Shifts toward the pinky were better |
| 20 Dec | 81 combinations, with left and right halves set separately | Boards with a half-key shift stayed at or near the top |
| 21 Dec | Half and half against mixes with a quarter key or a straight row | Half and half was first or close to it once a cover's crowding was priced gradually |

![The 81 left and right combinations compared on 20 December](images/stagger-81-boards.png)

An earlier pricing mistake made quarter-key rows look best. The rule that said when two fingers crowd each other switched off too suddenly, so a quarter key counted as much as a half. With a gradual rule, half and half came out ahead for the same letters.

Half a key on both rows is also the simplest to build. From version T8 on, that is the only board.

## What layout designers taught me

On 19 December I read how experienced designers work, before changing the search. The best ones use analyzers to narrow the field, then trust repeated checks and their own hands.

1. **No score is objective.** Genkey's author says its score reflects personal preference ([genkey docs](http://www.semilin.dev/genkey/docs.html)). Hands Down's designer treats layouts within about 3% effort as equal ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)).
2. **Same-finger pairs come first, then finger load.** Apsu ranks them that way, then finger and row comfort, then sideways stretches ([Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html)).
3. **Never chase one number.** Pushing same-finger pairs very low overloads the pinky and ring fingers.
4. **More than one text.** Results depend heavily on what the layout is scored on.
5. **Type on it.** Awkward patterns often only show up in real use, and learning a layout can take months ([Getreuer](https://getreuer.info/posts/keyboards/alt-layouts/)).

### What I changed because of it

| Advice | What Troter did before | What it does now |
| --- | --- | --- |
| Distance counts | Reach was worked out but never charged, so only 45% of letters sat on the home row | It is charged. The home row went to 62% that day |
| A rule has to be worth learning | Any gain was enough to keep a rule | Each rule costs 0.5 points |
| Check several texts | One blend of English | Six texts, two of them never used in the search |
| Repeat the search | One run decided | Several starts per run, plus random ones |
| Check both thumbs for Space | Rolls and redirects ignored the thumbs | Both hands are tried, and priced |

One piece of advice didn't hold up in the data I used. Many designers prefer inward rolls, but the typists I measured were equally fast both ways. Comfort may still differ.

The last piece of advice, typing on it, hasn't happened yet.

## The typing rules

A rule changes what a key types, depending on what came just before. Every rule is optional, and the search drops any that don't earn their place. The examples come from the two best layouts so far. The results section has all 28 rules of the steadiest one.

| Rule | What it does | Example | Added in |
| --- | --- | --- | --- |
| Alternate fingers | A neighboring finger may take a key, so no finger presses twice in a row | Any top or bottom key | From the start |
| Magic | One key whose letter depends on the last letter. After most letters it repeats | After `a`, Magic types `l` | From the start |
| Adaptive swap | Two keys trade letters after a certain letter | After `i`, A and O trade | From the start |
| Chiral swap | Two keys trade depending on which hand pressed last | Period and Q | From the start |
| Symbols on Shift | A second symbol on a punctuation key | Shift and period type `!` | T5 |
| Swap after two letters | Two keys trade after two certain letters | After Space `t`, O and S trade | T8 or earlier |
| Rules after Space | Rules can act on the first letter of a word | After Space, Magic types `m` | T10 |
| Swap families | The same swap after several letters counts as mostly one thing to learn | H and M trade after `o`, `a`, `i` and `r` | T11 |
| Magic phrases | Magic types several letters | After `in`, Magic types `g` and a space | T12 |
| Three keys rotating | Three keys pass their letters around, all at once | After `u`: key N types `e`, key H types `n`, key E types `h` | T12 |
| Hold Magic for a capital | After a phrase that ends in a space, keep Magic down and the next letter is a capital |  | T12 |
| Word pairs | Two keys held together at the start of a word type the whole word and its space | `l` + `d` types `like` | T15 |
| A letter on a thumb | One letter may move from its finger key to a spare thumb key | X | T21 |
| A capital on a finger | The thumb letter's capital is Shift and a symbol key | Shift and apostrophe type `V` | T25 |

Word pairs only use letter pairs that start fewer than 1 in 20,000 English words. The first letter appears at once and is already correct, so nothing waits and nothing gets erased.

There is also a **Magic swap**: after a certain letter, Magic types one letter and that letter's own key repeats instead. After `s`, Magic types a comma and X repeats.

### Tried and dropped: mirrored letters

From T11 to T20, a letter could have a second key on the other hand's thumb. It scored well, and I still took it out in T21.

With two keys for one letter, you have to know which one is better **before** you press it. The scorer knew, because it looked at the next two keys as well. Here is what the same T20 layout scored when it was allowed to know less:

| How the key gets picked | Score |
| --- | --- |
| Looking at the next two keys too | 22.4 |
| Only the last two keys | 19.5 |
| Only the last key | 17.4 |
| No second keys | 17.1 |

Most of the gain came from knowing the future. Going by the last key alone, the second key was used about 3 times in 10,000 presses. Magic phrases stayed, because each one has a single clear use you can learn.

### Limits that keep rules honest

- A Magic phrase may not replace typing that already works. It stays only if the rest of the typing is at least as good with it (T13).
- Each rule costs 0.5 points, and the same swap after another letter costs 0.2 (T16).
- Each thumb has a limit on how much work it can do (T12).
- A letter may sit beside Shift only if its capital is on a finger key. Otherwise every such capital needs the same thumb twice in a row, and a sticky Shift doesn't change that (T25).
- Nothing sits beside Space. Every word starts and ends there, and no rule can help a word that ends in that letter (T25).

## What typing really costs

Most of the prices in the score come from public typing data. One point is about 4% of a key press for every 100 presses.

| Data | What it has | Used for |
| --- | --- | --- |
| [TypeGG](https://tgg.akl.gg) (CC0) | 41 million timed key presses by 32 people with known fingering, 34 combinations of a typist and a layout, 26 of them not QWERTY | Rolls, redirects, same-finger moves, typos, thumbs |
| [136M Keystrokes](https://doi.org/10.1145/3173574.3174220) | Typing tests from many thousands of people, almost all on QWERTY. I used 1.28 million clean key pairs | First version of the costs: stretches, scissors, pinky moves |
| [How We Type](https://doi.org/10.1145/2858036.2858233) | 30 typists with their fingers filmed | What it costs when another finger takes a key |

The comparison is always between **the same letters typed on different layouts**. Common words are typed faster, so without that, a layout that rolls common words would look better than it is. Every person counts equally.

### Rolls, redirects and same-finger moves

| Movement | Time against switching hands, % of a key press (95% range) |
| --- | --- |
| Two fingers of one hand (a roll) | 24 faster (20 to 28) |
| Same finger twice | 44 slower (32 to 55) |
| Same finger, one key between | 14 slower (11 to 16) |
| Redirect, on top of the rolls in it | 19 slower (16 to 21) |
| Third key of a one-hand roll | 8 slower than the second (5 to 13) |
| Distance from the home key by itself | No clear effect |

- Rolls were faster for 31 of the 34 combinations, with no trend between 70 and 221 words per minute.
- Inward and outward rolls were equally fast.
- When another finger rescues a same-finger pair, it is still 12% slower than switching hands.
- A roll right after a same-finger pair loses 15% of a key press.
- One hand gains most of its speed with two keys in a row, and nothing more after three or four.

### Not every roll helps

Marks left of the line are faster than switching hands. Bars are 95% ranges.

![Time saved by each kind of roll, by finger pair and row](images/roll-savings.png)

Pinky and ring two rows apart is clearly slower than switching hands. So is ring and middle two rows apart. That is why each kind of roll has its own price.

### Typos and stumbles

Time alone made redirects look nearly harmless. So I also counted typos, and stumbles (presses that take over twice as long as usual), on 26 million letter presses by 27 people.

| Movement | Time | Typos | Stumbles |
| --- | --- | --- | --- |
| Redirect | 20% slower | 25% more | 42% more |
| Redirect without the index, on top of that | 15% slower | 19% more (uncertain) | 109% more |
| Same finger, one key between | 10% slower | 20% more | 16% more |
| Third key of a one-hand roll | 6% slower | 19% more | 37% more |
| Roll on one row | 25% faster | 6% fewer | No clear effect |

One typo costs about nine key presses. With typos included, a redirect costs about 23% of a key press.

### Thumbs

Until version T21 the thumbs were only charged for their own work. This was measured around Space, with 31 people and about 13 million presses. Some of them use the left thumb and some the right.

| Movement | Time (95% range) |
| --- | --- |
| Index, middle or ring, then the same hand's thumb | About 10% faster than the other hand's thumb |
| Pinky, then the same hand's thumb | 5% faster (0 to 10) |
| Thumb, then a finger of its hand on the home or top row | 5% faster (0 to 9) |
| Thumb, then a finger of its hand on the bottom row | 2% slower (8 slower to 2 faster) |
| Roll toward the pinky, then back to the thumb | 6% slower (0 to 13) |
| Finger, its own thumb, the same finger | 8% slower (3 to 13), on top of the usual cost |
| Letters before and after Space on one hand, two fingers | 12% slower (10 to 15), whichever thumb types Space |
| Thumb, then a roll on its hand | 10% slower (0 to 21) |

## The score

Higher is better. Prices are in points for each 1% of key presses, and these are the ones T25 used. The newest are in [`prices.toml`](../scorer/prices.toml), and [the section on prices](#what-the-prices-are-worth-t30-to-t32) says what changed since. "Measured" means the typing data above. "Judgment" means I chose it, mostly for comfort.

| Item | Points per 1% | Where it comes from |
| --- | --- | --- |
| Same finger twice, no rescue possible | −12, then −40 above 0.5% and −78 above 1% | Measured; the steps are judgment |
| Same finger twice, another finger takes one key | −8, then −25 above 0.25%, plus the reach and crowding | Judgment. By time alone it would be about −1. It was −1 until T24 |
| Same finger, one key between | −5, or about −3.5 in all when it can be rescued | Measured |
| Same key twice | −40 | Judgment. Measured: −12, the price until T24 |
| Rolls | From +6.6 to −7, by finger pair and row | Measured |
| Third key of a one-hand roll | −2.1 | Measured |
| Redirect | −5.7, then −18 above 1.4% | Measured with typos; the step is judgment. Until T24: −12 above 1.7% |
| Redirect without the index | Another −5, then −25 above 0.2% | Measured, plus judgment |
| Index or middle stretching sideways | −2.6, rising in two steps | 136M data, plus judgment |
| Scissors, full scissors | −2, −5 | Judgment |
| Bottom row, ring finger down | −1, −1.2 | Measured |
| Reach | −0.5 | Half kept for comfort |
| Pinky off its home key | −0.6, then −3.6 above 3.5% | Judgment |
| Finger, then the same hand's thumb | +1.2 pinky, +2.2 ring, +2.5 middle, +2.6 index | Measured on Space |
| Thumb, then a finger of its hand | +1.0, or −0.5 on the bottom row | Measured on Space |
| Roll outward, then back to the thumb | −1.6 | Measured on Space |
| Letters around a thumb key on one hand | −3.0 | Measured on Space |
| Finger, its own thumb, same finger | −2.0 | Measured on Space |
| Thumb, then a roll on its hand | −1.2 | Half of what was measured |
| Key presses saved | +2 | Judgment, set low on purpose |
| Each rule | −0.5 points in total, −0.2 for a repeated swap | Judgment |

There are smaller costs for finger and hand load, long one-hand runs and thumb overwork. Every number is in one file, [`prices.toml`](../scorer/prices.toml).

The step for redirects is there because Gallium has about 1.6%, and I want redirects to be at or below that. The measured cost alone would allow more.

**Scores only compare within one version.** The prices changed almost every time, so a higher number in a later version doesn't mean a better layout.

## Troter's own scorer

Up to version T19 the searches ran on a changed copy of [mana2](https://codeberg.org/Zakkkk/mana2). T20 replaced it with a scorer written for Troter. It is 12 to 15 times faster, so a three-hour search now does more than a day and a half did.

What it does with a keyboard, a layout and a text:

1. **Types the text.** Capitals become Shift, and Magic, swaps and word pairs do what the layout says. The score is about the keys that get pressed, not the letters in the text.
2. **Chooses the fingers.** Where two or three fingers can reach a key, it takes the cheapest one for each group of up to three keys.
3. **Counts** every key, every pair, every two keys with one between, and every group of three.
4. **Adds up the prices** and says what each kind of movement cost or earned.

### How it was checked

| Check against the old scorer | Result |
| --- | --- |
| Every key, pair, skip and group of three on 20 layouts and 12 other boards | 0 of 15.9 million values differed |
| The same text typed with 160 sets of rules | The same key presses every time |
| Total scores of 20 layouts | 18 within 0.01 points, the other 2 within 0.12 |

### What the switch revealed

Mana2 counts only the 2,000 most common groups of three keys. That is a sensible shortcut for comparing finished layouts. A search finds the gap, though: it moved redirects into rarer words, where nobody counted them. **A fifth to a third of my layouts' redirects had been hidden that way.** The new scorer counts every group.

## How the search works

Fourteen searches run side by side, each from its own starting layout, and then they trade what they found.

1. **Start** from the ten best different layouts of earlier runs, plus four random ones.
2. **Move letters.** Make the best trade of two keys, again and again, until none helps.
3. **Offer rules.** Try about 2,000 possible rules, picked by how often they apply and how awkward the keys are.
4. **Keep what pays.** A rule stays only if it earns more than its price. Old rules that stop paying are dropped.
5. **Shake.** A few keys trade places at random, some rules are taken away, and steps 2 to 4 run again.
6. **Share.** Every search gets offered every rule that any other search found.
7. **Trim.** The best layouts are shown with 80, 60, 40, 30, 20 and 10 rules, to see what the rest are worth.

A separate program then plays keyboard: it takes the scored key presses and types the whole text back from the rules alone. That catches rules that would type the wrong thing. The best layouts here made **0 mistakes in 6.9 million characters**.

### Sharing beats waiting

In T20's run, the layout that ended up leading stopped improving about 10 minutes into a 65-minute first stage. When the searches then shared their rules, it went from 22.6 to 24.6 in 2 minutes. T23 is built around that:

|  | Until T22 (3 hours) | T23 (1 hour) |
| --- | --- | --- |
| First stage | About 70 minutes | 12 minutes |
| Sharing rules | One round of about 50 minutes | Five rounds of about 7 minutes |
| Finals | About 40 minutes | About 8 minutes |

In a 9-minute test from the same start, the new timing reached 27.1 and the old one 26.8. That is one small test, but it fits the logs.

### The text

Since T33 the search uses 9.1 million characters: equal parts of web pages (iWeb samples), Reddit comments, MonkeyRacer quotes and chat from the keyboard community. Other text of each kind is kept out of the search as a test, with TypeGG quotes for the quotes. Until T32 it was 6.9 million characters without the chat.

## Every version

Each version answered a problem the one before it showed. All of them worked on the same thing: English, for Tetra.

| Version | What was new | What made me do it, or what came of it |
| --- | --- | --- |
| T3, T4 | Letters, rules and stagger searched together | A full home row at last, once reach was charged |
| T5 | Symbols on Shift. First costs from the 136M data | The long final searches found nothing the second stage hadn't |
| T6 | Every rescue by another finger costs something | The best layout put U, I and M on one finger and counted on rescues |
| T7 | Full code review, eleven fixes | Some prices were counted twice, or used in one place and not another |
| T8 | One board only. A separate program types the text back | About 1 character in 50,000 couldn't be typed before |
| T9 | Nothing held in place, no limit on rules, new mixed text | Two rules could claim the same key press |
| T9b, T9c | Pinky and ring moves priced by feel | Curling the pinky down had cost almost four times too much |
| T10 | Rules that Space triggers | Two such rules gained 2.4 points on the best layout |
| T11 | Mirrored letters, swap families | First winner picked by its worst result across several texts |
| T12 | Magic types several letters, hold Magic for a capital | Fewer key presses count as a gain |
| T13 | A phrase may not replace typing that works | Phrases were taking over good rolls |
| T14 | Rolls measured on TypeGG's typists | Rolls had been worth almost nothing. A random start beat the old best |
| T15 | Word pairs, and costs for long one-hand runs |  |
| T16 | Every rule must earn 0.5 points | One layout had 133 rules. With the price, 27 were left |
| T17 | Redirects pushed toward Gallium's level | T16's layouts had about twice Gallium's redirects |
| T18 | A separate price for each kind of roll | One price for all rolls had paid for bad ones |
| T19 | Redirects priced with their typos | Time alone made them look nearly free |
| T20 | Troter's own scorer | The old one hid a fifth to a third of the redirects |
| T21 | One key per letter. One letter may move to a thumb | Two keys for a letter meant knowing what comes next |
| T22 | Thumbs priced together with the fingers | On one layout, moving Space to the other hand changed the score by 0.02 |
| T23 | Short stages that share rules more often | Searches stopped improving long before the first stage ended |
| T24 | No letter beside Shift | Its capital is the same thumb twice, every time. The score had only looked at how rare that is |
| T25 | A capital may move to a finger key. Nothing beside Space. Much higher prices for same finger twice, same key twice and redirects | Full Troter EN's same finger twice was more than double chog-v2's, because the search leaned on neighboring fingers to rescue it |
| T26 | A rule must earn 0.8 points. No reward for two-row jumps. The night split into rounds with new random starts | T25 cut same finger twice from 1.31% to about 0.5%, but needed 34 rules and doubled its two-row jumps |
| T27 | A price for the hand opened wide: pinky and index both reaching outward | I saw "com" pull pinky and index apart in T26's layouts, and it had cost almost nothing |
| T28 | A pair on one finger only counts as saved where another finger can really take it | A finger rests on its home key, so a neighbor can't take that key first |
| T29 | A rule costs 1.2. Words typed two ways cost something. Every result is checked on whole text. Shorter rounds, more random starts | Playing whole texts through T28's best showed rules that hardly earned their price |
| T30 | Not a search: T29's search with one price changed in each round | Both unchanged rounds ended on T29's best layout. They also began from it, so this says less than I first thought |
| T31 | A base without price steps, and six families of prices at half and at double | Without the steps, redirects rose to 2.4% and 3.3%. Three families decide the layout |
| T32 | Finer levels for those three families, each searched twice, the base three times | Between 0.75 and 1.5 times the price of the same finger, the letters stay the same. A cheaper redirect tips the whole layout over |
| T33 | A rule costs more the harder it is to live with. A short step of one finger with a key between costs less. Four kinds of text in equal parts | 14 rules instead of 18, with a better score by the same prices |
| T34, T35 | T33's scoring, tried on other shapes of the board | Not written up yet. The best layout so far came out of T35, on the same board as before |

T10 and T16 were tested but never run in full. T12 to T15 and T18 to T24 were stopped early, because a better idea was ready.

T28 was stopped when T29 was ready, and T30 after three rounds.

### What the prices are worth (T30 to T32)

After T29 I stopped looking for a better layout for a day and asked what the prices themselves do. Each round is the same search, from the same starts, with one family of prices changed. The unchanged search runs more than once with other random numbers, which shows how much two runs differ by chance.

What T31 showed, in 14 rounds of 12 minutes with no typing errors:

| Price family | At half | At double | What I take from it |
|---|---|---|---|
| The same finger twice | 0.56% | 0.15% | It decides the layout, and the base was too cheap |
| Redirects | 4.0% | 1.04% | It decides the layout, and the base was too cheap |
| A rule | 34 rules | 3 rules | It decides the layout. The base gives 7 to 10 rules |
| The same key twice | 0.18% | 0.17% | At a floor: the price doesn't matter |
| The same finger with one key between | 1.14% | 0.69% | The base is already at its floor |
| Bottom row, pinky movements, scissors | within chance | within chance | No effect I can tell from chance |

Two unchanged rounds differed by about 1.0 in score, 0.85 points of redirects, 0.10 of same finger and 3 rules. Smaller differences than that mean nothing.

The other thing T31 showed is that the steps in T29's prices were doing real work. T29 charged redirects 5.7, and 18 above 1.4%, and its best layout stood at 1.398%: right at the step. Without steps the search let redirects double. T32's base has no steps but charges more: the same finger twice at double and redirects at one and a half. In a short test that gave redirects of 1.56%, beside Gallium's 1.57%.

Before these runs I compared the prices with what I had measured. At T29's best layout the same finger twice cost about 37 points per 1% of presses, where typing time says about 12. Redirects cost 5.7 where time says about 5, and a key between 5 where time says 3.5. So T29 charged the same finger about three times what time alone supports. That is a choice about comfort and typos, and I can't prove it. I also read what other people's analyzers charge and what the studies say: [`docs/sources-review.md`](../docs/sources-review.md).

**T32** tried finer steps around the new base, in 27 rounds of 20 minutes:

- **The same finger twice:** from 0.75 to 1.5 times its price the letters hardly move. Only the number of rules changes a little.
- **Redirects:** at two thirds of the price they jump from about 1.5% to 3.4%. From 0.83 times on they stay near 1.5%. There is a cliff, and nothing in between.
- **A rule:** up to 1.25 times the price, the layouts keep 15 to 20 rules. At 1.6 times they keep 6, on quite different letters.

It also showed a mistake in my setup. Repeated rounds came out exactly the same, because they began from the same layouts and the search from one start leaves little to chance. So "it ended on the same layout again" proves less than it sounds. I had called T29's layout stable for that reason, and T32 then found better ones by almost the same prices.

### Four kinds of text (T33)

Until T32 the search saw web pages, Reddit comments and typing quotes. Chat was only a test. T33 searches on all four in equal parts, and keeps other text of each kind aside to check on. Then I searched on one kind at a time, to see what a layout for everything gives up:

| Searched on | Loses most on | By how much |
|---|---|---|
| All four | Chat | 7.6 points |
| Web pages only | Chat | 9.6 |
| Reddit only | Chat | 11.9 |
| Quotes only | Chat | 9.4 |
| Chat only | Quotes | 12.6 |
| All four, with more chat | Chat | 4.9 |

"Loses" is the distance to the best layout for that kind of text. Chat is the odd one out. The chat comes from one community about keyboard layouts, so it isn't chat in general. T33 was stopped after 7 of its 10 rounds.

## Does the score say how fast people type?

A search finds whatever the score rewards, so the score has to be about something real. On 24 December I checked it.

**How.** TypeGG's data has people typing the same words on different layouts. For every word I took the time it really took, and what my scorer charges for that word on that layout. Then I took out how fast each word is for everybody, and how fast each person is with everything. What is left shows whether a word takes longer where the score charges more. That gave 26 typists and layouts, 17 different layouts and 4,371 words.

![Real time per point charged, for six parts of the score](images/score_against_typing.png)

*1 means a point costs exactly the time it stands for. 0 means the score charges for something that takes no time. The bars are two standard errors.*

| Part of the score | Real time per point | Without QWERTY |
|---|---|---|
| Rolls | 0.94 ± 0.11 | 1.07 ± 0.10 |
| One key between | 0.78 ± 0.12 | 0.78 ± 0.25 |
| Redirects | 0.34 ± 0.02 | 0.39 ± 0.05 |
| Same finger twice | 0.11 ± 0.05 | 0.20 ± 0.04 |
| Scissors and stretches | 0.19 ± 0.10 | 0.52 ± 0.37 |
| Key places, mostly reach | −1.04 ± 0.50 | −0.84 ± 0.30 |
| **The whole score** | **0.19 ± 0.07** | **0.33 ± 0.04** |

**What I take from it**

- Rolls are priced about right.
- The same finger twice costs several times more in the score than in time. I knew that, because I raised it for comfort. Now there is a number for it.
- Reaching away from the home keys showed no slowdown. If anything it goes the other way, and I don't know why.
- Fast and slower typists give the same picture.
- **A better score doesn't have to mean faster typing.** Going by time alone, my layout from 22 December comes out slightly ahead of the newer ones, because it rolls more. It also has more than twice their same-finger pairs, and 28 rules.

**What it can't say**

- It only has words typed without a mistake and without a pause. Typos aren't in it, and redirects and same-finger pairs cause more of them.
- It says nothing about strain or comfort.
- Rolls and redirects got their prices from much of the same data, so for those two it isn't an independent check.
- 17 layouts are few, and the people are volunteers on ordinary keyboards.

The code is in [`typing-data/score-check/`](../typing-data/score-check/).

## Results so far

### The best so far (24 December)

![Full Troter EN so far: the keys and all 14 rules](images/full-troter-en.png)

```
  b l y d m    p f o u -
c n r s t g    , h a e i .
  z q x k v    ' j " : ?
```

Thumbs: left Backspace, Space, Enter. Right Shift, Magic, W. Backspace is not in the score.

| Kind | Rules |
|---|---|
| Magic | after Space: C · after other letters it repeats |
| Two keys trade after one letter | after `a`: H and L · after `i`: H and O · after `u`: E and O · after Space: B and comma, and M and P |
| Three keys rotate after one letter (all at once) | after `n`: C types r, G types c, R types g |
| Two keys trade after two letters | after Space `t`: O and S · after Space `n`: O and S · after `us`: E and O |
| Magic swap | after `s`: Magic types Y, R repeats |
| By the hand that pressed last | comma and Z trade · J and L trade |
| On Shift | W on the comma key · `!` on the apostrophe key, which isn't counted as a rule |

A separate program typed 9.1 million characters back from the rules alone, with no mistake. The layout is in [`t35-best.json`](../layouts/t35-best.json) and its prices in [`prices-t33.toml`](../layouts/prices-t33.toml).

### The full comparison

Every layout is counted on my board with its own rules, without combos. The five texts are web pages, Reddit comments, typing quotes and chat for the search itself, then other text of each kind that the search never saw. Scores use T33's prices, so they can't be compared with older ones on this page.

| | **Full Troter EN** | 23 Dec | 22 Dec | Gallium | Cure | Eclipse | chog-v2 | Opal | Amber | QWERTY |
|---|---|---|---|---|---|---|---|---|---|---|
| **Score** | | | | | | | | | | |
| Search text | **−9.5** | −18.1 | −47.0 | −45.8 | −54.3 | −61.1 | −74.9 | −105.0 | −94.6 | −357.0 |
| Web pages | **−11.2** | −18.1 | −48.5 | −42.9 | −55.3 | −63.2 | −75.6 | −109.0 | −97.0 | −374.2 |
| Reddit comments | **−3.0** | −10.9 | −39.5 | −40.1 | −49.4 | −55.6 | −69.3 | −99.5 | −91.7 | −352.1 |
| TypeGG quotes | **−20.3** | −25.7 | −55.8 | −56.1 | −63.9 | −72.4 | −86.4 | −116.4 | −105.4 | −380.0 |
| Keyboard chat | **−7.4** | −23.0 | −54.0 | −45.0 | −49.3 | −64.4 | −78.1 | −106.2 | −87.3 | −349.6 |
| **% of key presses** | | | | | | | | | | |
| Same finger twice, counted the usual way | **0.29** | 0.32 | 0.78 | 0.59 | 0.71 | 0.78 | **0.29** | 1.15 | 0.55 | 3.73 |
| Left when another finger helps | 0.08 | 0.12 | 0.31 | 0.18 | 0.19 | 0.16 | **0.07** | 0.24 | 0.20 | 0.91 |
| Same finger, one key between | 3.16 | 2.99 | 2.79 | 3.73 | 3.72 | 4.27 | 2.94 | 3.52 | **2.61** | 7.11 |
| Same key twice | 0.14 | 0.16 | 0.24 | **0.13** | 0.14 | 0.14 | 0.48 | 0.20 | 0.16 | **0.13** |
| Redirects | 1.43 | **1.41** | 1.71 | 1.57 | 1.55 | 2.07 | 1.64 | 3.20 | 1.59 | 6.87 |
| Redirects without the index | **0.09** | 0.11 | 0.24 | 0.19 | 0.19 | 0.13 | **0.09** | 0.12 | 0.23 | 0.68 |
| Rolls | 22.2 | 21.7 | 23.6 | 21.6 | 21.6 | 20.7 | 17.1 | **26.1** | 15.0 | 21.7 |
| Scissors | 1.06 | 1.03 | 1.20 | 1.61 | 1.33 | 1.64 | 1.79 | 1.33 | **0.99** | 6.74 |
| Sideways stretches | 1.19 | 1.15 | 1.43 | 2.15 | 2.30 | 3.39 | **0.48** | 1.44 | 1.00 | 7.01 |
| **Rules to learn** | 14 | 18 | 28 | 0 | 3 | 0 | 11 | 13 | 14 | 0 |
| **Time against Gallium**, % | −1.1 / −1.3 | −1.2 / −1.5 | −1.7 / −1.9 | 0 | 0 / 0 | +0.1 / +0.1 | +0.2 / +0.2 | −0.2 / −0.2 | +0.3 / +0.3 | +2.9 / +4.0 |

- "Left when another finger helps" counts the pairs that still need one finger twice after a neighbor takes a key where it can. On paper it always does. People won't.
- The time is an estimate from the test above: every part of the score at the time it was measured to cost. Key places count as nothing, because no slowdown showed. The two numbers use the values with and without QWERTY. Thumbs, typos and thinking about rules aren't in it.
- The numbers are also in [`comparison-24-december.json`](../layouts/comparison-24-december.json).

### Earlier layouts

<details>
<summary>23 December, the best of T29: 18 rules</summary>

```
  p l m d y    f b u o -
q n r t s g    x h e a i ,
  z j k c v    . ' " : ?
```

Thumbs: left Backspace, Space, Enter. Right Shift, Magic, W.

| Kind | Rules |
|---|---|
| Magic | after Space: C · after other letters it repeats |
| Two keys trade after one letter | after Space: N and P · after `i`: H and O · after `e`: D and H · after `y`: H and S · after `d`: H and S |
| Three keys rotate after one letter (all at once) | after `a`: L types b, H types l, B types h · after `n`: R types g, K types r, G types k · after `u`: O types e, W types o, E types w |
| Two keys trade after two letters | after Space `a`: E and N · after `us`: E and N · after Space `t`: O and S · after Space `i`: E and N · after `an`: D and H |
| Magic swap | after `s`: Magic types C, X repeats |
| By the hand that pressed last | L and X trade · period and Z trade |
| On Shift | `!` on the apostrophe key · W on the period key |

Files: [`t29-best.json`](../layouts/t29-best.json), [`prices-t29.toml`](../layouts/prices-t29.toml).
</details>

<details>
<summary>22 December, T22 and T23: 28 rules</summary>

![The 22 December layout: the keys and all 28 rules](images/layout-22-december.png)

It held up best on texts it had never seen. Another one from that day scored higher on the search text, but it had 37 rules and dropped by half on keyboard chat.

![Every statistic for nine layouts on 22 December](images/comparison-22-december.png)

This comparison uses T23's prices and leaves out the thumbs in its shares, so its numbers differ from the ones above. "Full Troter EN" in it is the layout above it. Files: [`full-troter-en.json`](../layouts/full-troter-en.json), [`prices-t23.toml`](../layouts/prices-t23.toml), [`comparison.json`](../layouts/comparison.json).
</details>

### How much faster would it be?

Not much. By the times measured above, about 1% less than Gallium, and Gallium is about 3 to 4% faster than QWERTY by the same count. That leaves out the time to think about rules. Nobody has tested it.

## What didn't work, and what I got wrong

A search is very good at finding the places where the score is wrong. Most of these were found that way.

- **Alternate fingers were too cheap.** The search put common letters on one finger and counted on the neighbor to rescue it.
- **Rolls were worth nothing.** QWERTY-only data couldn't separate rolling from switching hands. TypeGG's data could.
- **One price for all rolls** paid for bad ones, such as pinky and ring two rows apart.
- **Redirects looked harmless**, because I only looked at time and not at typos.
- **A hidden cutoff.** Redirects moved into rare words that the old analyzer didn't count.
- **Too many rules.** Without a price per rule, one layout collected 133 of them.
- **Phrases replaced good typing.** Saving key presses paid so well that Magic took over rolls that already worked.
- **Mirrored letters needed the future.** They scored well only because the program could see the next keys.
- **Thumbs were left out** of rolls and redirects until T22.
- **Alternate fingers were still too cheap in T23.** Full Troter EN has the same finger twice in 1.31% of letter pairs, against 0.47% for chog-v2 and 0.93% for Gallium. On paper a neighbor rescues almost all of them. In real typing people won't always do that, and the price now says so.
- **Rules made their own problems.** In Full Troter EN, much of the same key twice comes from its own rules. After Space the I key types B, so "big" is that key twice in a row.
- **A letter beside Shift looked free**, because its capital is rare.
- **Long searches were mostly waiting.** Sharing rules did more in minutes than an hour of more shaking.
- **Column stagger with shared keys.** I tried to combine them on one board. With a full key width per finger, shared keys end up too far from one of the two fingers.
- **Repeats that weren't repeats.** Rounds with other random numbers came back the same, and I read that as a stable result.
- **I scored speed and comfort in one number** and didn't know how much of it was which until I checked it against real typing.
- **Bugs.** Two rules could claim one key press. Words in capitals came out wrong. A key could get lost between stages. The typing check exists because of these.

### What I changed my mind about

| I thought | Then I found |
| --- | --- |
| Inward rolls are better than outward ones | The typists were equally fast both ways |
| Rolling and switching hands are about equal | Rolls were about a quarter faster |
| More rules are always better | In one layout with 92 rules, the first ten earned 2.2 points each and the last ones 0.13 |
| Redirects must go as low as possible | Removing all of them would save 0.1 to 0.2 words per minute at 100, before counting typos |
| One thumb key per hand is enough | Three leave room for Enter, Shift and Magic |

## Reasons to doubt it

1. **Nobody has typed on it**, and the board hasn't been built. Everything here is calculated.
2. **Much of the score isn't about speed.** Against real typing, a point of it is worth about a fifth to a third of the time it stands for. The rest is my idea of comfort.
3. **The comparison favors my layout.** Every layout is scored on my board with my prices, and mine was searched for exactly that. The others were made for other boards and other goals.
4. **The rules are a lot to learn.** Some of them change what a home key types. The score charges for that, but the price is a guess.
5. **Alternate fingering is assumed.** The score picks the better finger every time. People won't.
6. **The data is limited.** It comes from about 30 volunteers, many of them fast, on ordinary keyboards. The site works out the fingering itself.
7. **The thumb prices are the newest and least certain.** They were measured on Space only, and Magic, Shift and Enter got the same ones.
8. **One board and one language.** I can't say yet how well Troter works on anything else.

## What is still open

- [ ] Search with the measured times as prices, and see how much speed the comfort prices give away
- [ ] Find out why reaching for a key shows no cost, before it decides anything else
- [ ] Price what happens when a hand comes back after one key on the other hand. For letters it looks about 14% slower, and the score barely charges for it
- [ ] Decide how many rules are worth learning
- [ ] Compare the final layout on akl.gg and other analyzers
- [x] A page to type on it with an ordinary keyboard, which times every kind of press ([`app/`](../app/README.md#typing-on-it))
- [ ] Type on it for a few weeks before calling it final
- [ ] Column-stagger keyboards, ordinary keyboards and other sizes
- [ ] Other languages, with accents and other alphabets
- [ ] An app that anyone can run, with settings for your own hands

### How layouts will be named

Setting + Troter + keyboard + language, using only the parts that make a layout different. The current one is **Full Troter EN**: "Full" because there is no limit on how many rules it may use, and EN for English. With no keyboard in the name, it is for Tetra.

## Reproduce it, sources and thanks

The search is in [`row-stagger/search/`](../row-stagger/search/), with [instructions](../row-stagger/search/HOW_TO_RUN.txt), and the scorer in [`scorer/`](../scorer/README.md). You need Python 3.11 or newer, gcc and your own text file. The layout is [`t35-best.json`](../layouts/t35-best.json), and the numbers behind the comparison are in [`comparison-24-december.json`](../layouts/comparison-24-december.json). The texts and typing data aren't included, because they belong to others.

- [mana2](https://codeberg.org/Zakkkk/mana2) and its contributors: the analyzer under every version up to T19, and still the outside check
- [akl.gg](https://akl.gg/) and the authors of Gallium, Cure (deeroh), Eclipse (duodeath), chog-v2 (lenchog), Opal (zak.7) and Amber (nathrema)
- [TypeGG typing data](https://tgg.akl.gg), CC0
- 136M Keystrokes: Dhakal, Feit, Kristensson and Oulasvirta, [Observations on Typing from 136 Million Keystrokes](https://doi.org/10.1145/3173574.3174220), CHI 2018. Research and non-commercial use
- How We Type: Feit, Weir and Oulasvirta, [How We Type: Movement Strategies and Performance in Everyday Typing](https://doi.org/10.1145/2858036.2858233), CHI 2016
- [Apsu's Alt project](https://github.com/Apsu/alt) on alternate fingering, and [Ikcelaks](https://github.com/Ikcelaks) for Magic Sturdy and Sequence Transform
- The designers whose guides shaped the first versions: Apsu, Alan Reiser (Hands Down), Semi (genkey), Pascal Getreuer and [layouts.wiki](https://layouts.wiki/guides/start/intro/)

The code and analysis were done with help from Claude, an AI model by Anthropic.
