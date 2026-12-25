# How to make a keyboard layout: everything I learned

*23 December 2026. This page collects what I found while making Troter, from designers, studies, typing data and my own mistakes. "Measured" means it comes from real typing data. "My choice" means nobody proved it. Papers marked (abstract only) were not read in full.*

**The short version**

1. Decide what you are designing for: whose hands, which keyboard, which language.
2. Get several texts, and keep two of them out of the search.
3. Give every movement a price, and know which prices are measured and which are comfort.
4. Search the letters, the typing rules and the fingering together.
5. Look for what the search is exploiting. It always finds the weak spot in the score.
6. Check the winner on texts it never saw, then type on it. No score replaces that.

**On this page:** [Data and texts](#1-data-and-texts) · [Movements and their cost](#2-movements-and-what-they-cost) · [Principles](#3-principles-for-placing-letters) · [Typing rules](#4-typing-rules) · [Searching](#5-searching) · [Checking](#6-checking-a-layout) · [The hand](#7-the-hand-and-the-keyboard) · [Mistakes](#8-mistakes-worth-knowing) · [Not known yet](#9-what-i-still-dont-know) · [Where to look](#10-where-to-look)

## 1. Data and texts

| What | Good for | Watch out for |
|---|---|---|
| Several kinds of text: web pages, chat, quotes | Seeing whether a layout is good at English or only at one text | One blend can hide a bad result. One of my layouts lost half its score on chat |
| Texts the search never uses | The only fair test | Keep them out from the first day |
| 5 to 10 million characters | Enough for groups of three keys | More text costs time and changes little |
| Real typing times with known fingering ([TypeGG](https://tgg.akl.gg), CC0) | What movements really cost | Volunteers on ordinary keyboards, many of them fast |
| [136M Keystrokes](https://doi.org/10.1145/3173574.3174220) | Very many people | Nearly all on QWERTY, so it can't tell rolling from switching hands |
| [How We Type](https://doi.org/10.1145/2858036.2858233), 30 typists on film | Which finger people really use | Small |

**How to measure a movement fairly:** compare the *same letters* typed on *different layouts*. Common words are typed faster, so without that, any layout that rolls common words looks better than it is. Count every person equally, not every key press.

**Count time and mistakes.** One typo costs about nine key presses. Redirects looked nearly free until I counted the typos they cause.

## 2. Movements and what they cost

Time is against switching hands, in % of one key press. Typos are more (+) or fewer (−). All measured on TypeGG's data ([details and ranges](../typing-data/README.md)).

| Movement | What it is | Time | Typos |
|---|---|---|---|
| Roll | Two fingers of one hand | 24% faster | 6% fewer on one row |
| Third key of a roll | Going on in the same direction | 8% slower than the second | +19% |
| Redirect | One hand, turning back | 19% slower than the rolls in it | +25% |
| Redirect without the index | The same with weaker fingers | Another 15% slower | +19%, uncertain |
| Same finger twice | One finger, two keys | 44% slower | +38% |
| Same finger, one key between | One finger, a gap | 14% slower | +20% |
| Another finger steps in | Alternate fingering | 12% slower | Not measured |
| Same hand's thumb after a finger | Letter, then Space | About 10% faster than the other thumb | Not measured |

More of what the data showed:

- **Not every roll helps.** Middle and index on one row are 22% faster. Pinky and ring two rows apart are 36% *slower*. Give each kind its own price.
- **Inward and outward rolls are equally fast.** Many designers find inward ones more comfortable, so this is a choice.
- **Two keys on one hand give most of the gain.** Three or four add little, and then nothing.
- **A roll right after the same finger twice loses most of its gain.**
- **Distance from the home row alone has no clear effect on speed.** Without a price for it, though, my search left the home row half empty. So it stays, for comfort.
- **Rolling helps slow and fast typists alike,** from 70 to 221 words per minute.

Other movements worth pricing, mostly for comfort: sideways stretches of the index, scissors (one finger up while its neighbor curls down), the bottom row, the load on each finger, and the pinky leaving its key.

## 3. Principles for placing letters

From experienced designers ([full notes and sources](how-layout-designers-work.md)):

- **Vowels together on one hand**, the most common consonants on the other.
- **Same-finger pairs first**, then finger load, then rows, then stretches.
- **Never chase one number.** Very few same-finger pairs overloads the pinky and ring fingers. More rolls bring more redirects.
- **Fingers are not equal.** The pinky gets the least work, the index and middle the most.
- **Keep common consonants off the inner columns**, where the index has to stretch.
- **No score is objective.** One designer treats layouts within about 3% as equal.

What my searches keep finding by themselves, also from random letters: **N R T S on one home row and H E A I on the other**. When independent starts agree on something, I trust it more than any single score.

## 4. Typing rules

A rule changes what a key types, depending on what came just before.

| Rule | How it works | Good for |
|---|---|---|
| Alternate fingers | A key between two fingers can be pressed by either | Same finger twice. Needs a half-key row stagger |
| Magic | One key whose letter depends on the last one. Otherwise it repeats | Double letters and awkward pairs |
| Swap after a letter | Two keys trade places after a certain letter | Nearly everything. The most useful kind |
| Swap after two letters | The same, but more precise | Common endings such as "ing" |
| Swap by hand | Two keys trade depending on which hand pressed last | Letters that are awkward from one side only |
| Magic phrases | Magic finishes a common word | Saving presses |
| Word pairs | Two keys that never start a word type a whole word | A few very common words |
| Symbols on Shift | A second symbol on a punctuation key | Freeing keys |

What I learned about using them:

- **Every rule must earn its place.** Without a price, one layout collected 133 rules. The first ten earned about 2 points each and the last ones almost nothing.
- **You must know the rule before you press.** Two keys for one letter scored well only because the program could see the next letters.
- **A rule can cause new problems.** After a swap, a word can need the same key twice.
- **A phrase shouldn't replace typing that already works.** Check the rest of the text without the saved presses.
- **Watch the thumbs.** Give each a limit. A letter beside Shift needs the same thumb twice for its capital, unless that capital sits on a finger key.
- **Combos cost time**, because the keyboard has to wait to see whether a second key comes. Rules that act on the last letter don't wait.
- **Stenography** goes much further: whole syllables at once. It is a different skill with a long learning time. Its idea of using rare key pairs is what word pairs borrow.

## 5. Searching

What worked, in the order I would do it again:

1. **Trade two keys**, always the best trade, until none helps. It is fast and gets most of the way.
2. **Shake.** Move a few keys at random and trade again. It gets out of dead ends.
3. **Start from several places, some of them random.** My best layout on unseen texts came from random letters.
4. **Offer thousands of possible rules**, and keep those that pay. Then remove the ones that stopped paying.
5. **Trade letters again after adding rules.** They change where letters should be.
6. **Let the searches share their rules.** Two minutes of that did more than an hour of waiting.
7. **Use short stages.** Mine stopped improving after about 10 minutes.
8. **Show the layout with fewer rules**, to see what the rest are worth.

And about the scorer:

- **Count every group of three keys.** Keeping only the most common ones hid a fifth to a third of my redirects in rare words.
- **Use steps.** A little of something bad is fine and a lot isn't, so the price should rise after a limit.
- **Make it fast.** Rewriting the scorer made it 12 to 15 times faster, which was worth more than any clever trick.
- **Scores only compare within one price list.**

## 6. Checking a layout

- [ ] A separate program types the whole text back from the rules alone, with no mistakes
- [ ] It holds up on texts the search never saw
- [ ] It still wins when the prices change a little
- [ ] The worst text decides, not the average
- [ ] Another analyzer agrees that nothing is badly off
- [ ] Look at which words cause the worst movements, not only at totals
- [ ] Check it with Space on either thumb
- [ ] Type on it for weeks. Getreuer expects at least a couple of months of daily practice

## 7. The hand and the keyboard

A layout can only be as good as the keyboard under it. The papers here come from PubMed, or from my [thumb key review](https://github.com/Theerealityofthings/Tetra/blob/main/docs/thumb-row-review.md), which has more of them.

**Fingers**

- When people try to move one finger, others move too. The thumb, index and pinky are the most independent, the middle and ring the least ([Häger-Ross 2000](https://doi.org/10.1523/JNEUROSCI.20-22-08542.2000), abstract only). That is where Troter's prices for pulling two fingers apart come from.
- The dominant hand's fingers were no more independent, so both hands can have the same prices (same study).

**Key spacing**

- For men with large fingers, 17 to 19 mm made no difference in speed or errors, and 16 mm side to side was worse ([Pereira 2013](https://doi.org/10.1177/0018720812465005), abstract only).
- From row to row, 16 to 18 mm made no difference, and **15.5 mm was worse for both small and large fingers** ([Pereira 2014](https://doi.org/10.1177/0018720813502524), abstract only).
- **This is a warning for my own keyboard.** Tetra's rows are 15 mm apart, and its pinky and thumb keys are 15 mm wide. Those studies used ordinary keyboards, so it may be different on a split one with little finger travel, but I need to test it before ordering boards.

**Key force**

- Fingers pressed no harder on 0.47 N keys than on 0.34 N ones, but about 40% harder on 1.02 N ones ([Rempel 1997](https://doi.org/10.1080/001401397187793), abstract only). So about 48 grams or lighter.
- In 632 new computer users, keys above 48 grams went with more hand and arm symptoms ([Marcus 2002](https://doi.org/10.1002/ajim.10067), abstract only).

**Wrists and arms**

- Split keyboards straighten the wrist sideways, from about 12° bent to within 5° of straight ([Marklin 1999](https://doi.org/10.1518/001872099779656770), abstract only).
- Tilting the halves up in the middle mostly helps the forearm ([Baker 2006](https://doi.org/10.5014/ajot.60.1.40), abstract only).
- Better posture is well supported. Less pain is not: results are mixed.

**Thumbs**

- The thumb is best where it naturally rests. Keys close to the palm and keys at full stretch are both slower ([Trudeau 2012](https://doi.org/10.1016/j.jbiomech.2012.07.012), [Wolf 2015](https://doi.org/10.4018/ijmhci.2015040103); phones and tablets).

**Row stagger or column stagger**

- Column stagger follows the lengths of the fingers. Half-key row stagger puts keys between two fingers, so either can press them.
- I couldn't combine them. With a full key width per finger, shared keys end up too far from one of the two.
- Half a key toward the pinky on both rows did best, or close to it, in 81 combinations.

**Speed isn't comfort.** Typing times can't see strain. Where they disagreed with my hands, I wrote the price down as my choice.

## 8. Mistakes worth knowing

| Mistake | What it did |
|---|---|
| Reach was calculated but never charged | Only 45% of letters on the home row |
| Alternate fingers were nearly free | Common letters piled up on one finger, and the search counted on a rescue |
| One price for all rolls | It paid for bad ones |
| Two-row jumps with the index earned points, because they are quick | The search added them on purpose |
| Saving presses paid too well | Magic took over rolls that already worked |
| Rare things looked free | A letter beside Shift, redirects in rare words |
| Only time was measured | Redirects looked harmless |
| Thumbs were scored by themselves | Moving Space to the other hand changed almost nothing |
| One text decided | The "best" layout lost half its score on another |

## 9. What I still don't know

- What is comfortable, as opposed to fast. Nobody has typed on my layouts yet. When I checked my score against real typing, [only part of it was about speed](../write-up/README.md#does-the-score-say-how-fast-people-type).
- How many rules people can really learn, and how much thinking about them costs.
- How often people really pick the better of two fingers.
- What it costs when a hand comes back after one key on the other hand. It looks about 14% slower.
- Whether any of this holds for other languages and other keyboards.

## 10. Where to look

| Source | What is there |
|---|---|
| [layouts.wiki](https://layouts.wiki/guides/start/intro/) | The best first guide, from the alternative keyboard layouts (AKL) community |
| [Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/) | Terms, limits and very many layouts |
| [Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html), Apsu | How a designer thinks, step by step |
| [Hands Down](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics), Alan Reiser | Limits for comfort, and why numbers mislead |
| [Getreuer's guide](https://getreuer.info/posts/keyboards/alt-layouts/) | Choosing and learning a layout, Magic keys |
| [genkey](http://www.semilin.dev/genkey/docs.html), [mana2](https://codeberg.org/Zakkkk/mana2), [akl.gg](https://akl.gg/) | Analyzers |
| [Apsu's Alt project](https://github.com/Apsu/alt) | Alternate fingering |
| [Adaptive swaps](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/), [Sequence Transform](https://github.com/Ikcelaks) | Rules in a keyboard's firmware |
| [Corpus guide](https://drop.com/talk/140542/layout-optimization-best-practices-the-corpus-part-1), [Ian Douglas's corpus](https://zenodo.org/records/5501838) | Choosing text |
| [Emulayout](https://emulayout.github.io/), [Layout Tryout](https://keyboard-layout-try-out.pages.dev/), [words filter](https://gfruit.github.io/typing/words-filter.html) | Trying a layout without the keyboard |
| [Troter's write-up](../write-up/README.md) | How each of my versions came about, with all the prices |

Written by Yves Glavtcheff with help from Claude, an AI model by Anthropic.
