# How layout designers work, and what we took from it

*Written on 19 December 2026, before search version T3. The advice from designers still holds. The parts about our own search are history: see [`CHANGES.txt`](../row-stagger/search/CHANGES.txt) for what happened next.*

## Summary

The best layout designers use analyzers to narrow the field, then trust repeated checks and their own hands for the final call; Tetra’s search matches their priorities but needs three scoring fixes and a round of validation.

- **Their philosophy:** same-finger pairs first, then a finger load graded by finger strength, then comfortable finger patterns and few lateral stretches. Rolls should run inward. No single number decides, and similar scores can feel very different.
- **Fixed today:** the home-row pull was missing from Tetra’s score, which left only 45% of letters on the home row. With it added, the share is 62%, inside the 61–64% of Gallium, chog-v2, Opal, Eclipse and Cure.
- **Scoring fixes:** none of the scoring gaps remain open. Fixed on 19 December: alt fingers are now used only to avoid same-finger use, which changed a test layout’s score by just 0.04; full scissors (AKL definition) measured 0.03%, below every rival (0.04–0.15%); inward rolls are now favoured (a short test reached about 2.8:1 with redirects at 1.10%), adaptive rules are capped at 8, and every search starts with no rules instead of inheriting 26 from an old layout.
- **To trust the result:** repeat the search, re-score on a second text and with softer weights, cross-check on akl.gg, hand-test the sharing distance, and type the top two candidates.

## How the best designers work

The experts treat analyzer scores as a guide, not a verdict, and every one of them finishes by typing on the layout. Five ideas come up again and again.

1. **No score is objective.** Genkey’s author says its score only reflects personal preference, so beating another layout’s score does not make a layout better ([genkey docs](http://www.semilin.dev/genkey/docs.html)). Hands Down’s designer says layouts within about ±3% effort are probably equal, and that similar scores can feel very different ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)).
2. **Same-finger bigrams first, then finger load.** Apsu, a prolific AKL designer, ranks same-finger bigrams first, then how much each finger carries, then the comfort of finger and row combinations, then lateral stretches ([Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html)). The pinky should have almost no same-finger bigrams ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)).
3. **Never optimise a single statistic.** Hands Down layouts deliberately accept some redirects to get better rolls, and are judged on real hands ([Hands Down Neu](https://sites.google.com/alanreiser.com/handsdown/home/hands-down-neu)). Pushing same-finger bigrams very low tends to overload the pinky and ring fingers ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)).
4. **Shape rules that make rolls work.** Put the vowels on one hand. Put the letters that usually follow vowels (like N) on the index home key, so rolls run from the outer fingers toward the index ([Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html)). Hands Down aims for about three inward rolls for every outward roll, because rolling outward toward the ring or pinky feels much worse ([Hands Down Neu](https://sites.google.com/alanreiser.com/handsdown/home/hands-down-neu)).
5. **Check across tools and texts, then type it.** Hands Down was checked on four analyzers and several corpora, with the configuration files published so others can reproduce it ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)). Apsu’s strongest advice is to try what you make: hidden same-finger bigrams, awkward finger patterns and straining stretches often only show up when typing ([Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html)).

## The metrics they trust, and where each one misleads

No layout can win every metric at once: more rolls brings more redirects, and more alternation means fewer rolls ([Layout Design Philosophy](https://edmondo-vault.pages.dev/2---Areas/Tech/Keyboards/Layout-Design-Philosophy)). The table lists what the experts watch and the known traps.

| Metric | What it measures | Expert guidance | Known trap |
| --- | --- | --- | --- |
| Same-finger bigrams (SFB) | Two keys in a row on one finger | Most noticeable; over 0.3% on one finger is felt, over 1% is annoying, any on the pinky bothers | Pushing it very low overloads pinky and ring |
| Same-finger skipgrams (SFS) | Same finger with one key between | Spread words over more fingers | Usually ignored by early tools |
| Finger load | Share of keystrokes per finger | Graded: pinky least, index and middle most | Equal loads are wrong |
| Distance / reach | How far fingers travel from home | Genkey weights sideways travel extra ([genkey docs](http://www.semilin.dev/genkey/docs.html)) | Missing it empties the home row |
| Lateral stretch (LSB) | Neighbouring fingers two columns apart | Keep common consonants off the centre column | Grows when the index carries too much |
| Rolls, alternation, redirects | How three-key sequences flow | Balance them; in:out rolls about 3:1 | Good bigram stats can still hide awkward trigrams |
| Finger speed | Same-finger work weighted by distance and finger dexterity | Useful but “take it with a grain of salt” ([genkey docs](http://www.semilin.dev/genkey/docs.html)) | Built on guessed finger speeds |

Sources for the SFB and balance thresholds: [Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics) and [Hands Down Neu](https://sites.google.com/alanreiser.com/handsdown/home/hands-down-neu). Oxeylyzer weights finger strength as index 5.5, middle 4.8, ring 3.6, pinky 1.4, and weights same-finger pairs by gap: 1 for adjacent, 0.5 with one key between, 0.25 with two, 0.125 with three ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)).

Two further traps apply directly to Tetra. Stats only hold for the fingering the layout was designed for: Octa8’s same-finger rate jumps from 1.29% to 4.76% when typed with standard fingering. And which thumb presses Space changes rolls and redirects a lot, so both thumbs should be checked ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)).

### The AKL community’s order of priorities

The layouts.wiki guide ranks the goals as speed first, then accuracy, then comfort ([layouts.wiki](https://layouts.wiki/guides/start/intro/)):

1. **Speed:** fewest same-finger bigrams.
2. **Accuracy:** fewest redirects, especially weak redirects that don’t involve the index or thumb.
3. **Comfort:** fewest lateral stretches and scissors.

The same three are also counted across skipgrams, which the guide says start to be noticeable around 80 WPM. As a reference point, recommended AKL layouts have full scissors on only about 0.03–0.10% of bigrams. Tetra’s comparison currently reports a broader scissor measure, so it needs a full-scissor line to check against that range.

Two cautions from the same guide apply to Tetra. Adaptive keys can need small pauses in words like “ahead”, and none can fix weak redirects. Getreuer’s guide adds that the usual metrics are “not great” proxies for comfort, that optimizers can get stuck in local optima, and that judging a layout takes weeks of real use ([Getreuer, alt layouts](https://getreuer.info/posts/keyboards/alt-layouts/)).

## Corpus: the text the layout is tuned for

The text a layout is scored on shapes the result, so the experts check their layouts on more than one. The Keyboard layouts doc states that results depend heavily on the corpus, and that punctuation alone changes same-finger figures enough to report two numbers ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)).

- **What the experts use:** that doc takes bigrams and trigrams from Norvig’s English data, consonant trigrams and apostrophes from TypeRacer, and space trigrams from the MonkeyType quotes corpus. Spaces take part in about 55.6% of all trigrams.
- **Several texts, not one:** Hands Down was scored on 40k words of English, 10k of code, a code-and-English mix, Alice in Wonderland and a 200k-word mixed test. It also includes every standard character, because some analyzers inflate scores for layouts missing characters the text uses ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)).
- **Size:** a few megabytes is more than enough ([drop.com corpus guide](https://drop.com/talk/140542/layout-optimization-best-practices-the-corpus-part-1)).
- **General or personal:** that guide favours a personal corpus. Tetra’s goal is general English, so a broad, mixed text is the right choice here.
- **Ian Douglas’s corpus:** randomly generated text whose letters and letter pairs match English or program code ([Zenodo](https://zenodo.org/records/5501838)). It’s useful as an independent second check.

**Where Tetra stands:** our 10 MB blend is 70% web text (iweb), 15% MonkeyRacer quotes, 10% Reddit and 5% AKL. That is broad and well sized. What’s missing is a second, independent text to confirm the winner holds its place.

## Where the Tetra search differs from expert practice

The Tetra search already follows most expert practice: same-finger pairs come first, finger load is graded, the pinky is protected, and the text is broad English. Six gaps remain; the first is already fixed in the run that started at 15:18.

| Gap | What the experts do | What the Tetra search did | Effect |
| --- | --- | --- | --- |
| Home-row pull | Distance is part of the score; every proven layout puts 61–64% of letters on the home row | Reach was calculated but never weighted | Last winner had only 45% on the home row; **fixed** (reach weight −0.25, now 62%) |
| Inward vs outward rolls | Hands Down aims for about 3 inward rolls per outward roll | Inward rolls get a tiny bonus, outward rolls none | Last winner was about 1:1 (10.1% in, 9.8% out); chog-v2 reaches 1.8:1 |
| Number of adaptive rules | Adaptive-swap designs use about 4 rules for a “lite” set and 5–8 for a full one, ranked by payoff ([adaptive swaps](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/)) | Any rule that helps the score by 0.1 is kept; learning cost is free | Last winner used 25 adaptive rules (5 swap pairs plus 15 one-way changes), 7 magic rules and 1 magic-swap |
| Fingering realism | Stats only hold for the fingering a typist will actually use ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)) | The scorer picks the best finger for every bigram and trigram separately | Optimistic: a real typist won’t switch fingers on a key that freely; alt-fingering gains are probably overstated |
| One text | Checked on several corpora and analyzers | One 10 MB English blend | Unknown how much the winner depends on that text |
| Untested assumptions | Typed and hand-tested | Sharing distance (10.7 mm) and reach-over cost (up to half an unfixable same-finger pair) are estimates | These decide which stagger wins |

**Already in line with the experts:** same-finger pairs weighted 2.5× on the pinky and 1.3× on the ring; graded finger allowances (pinky 6.5%, ring 10%, middle 14%, index 18%); hand balance; the vowel block emerging on one hand; Magic only on letters rarely doubled; no combos.

## What it takes to get accurate results

An accurate result is one that keeps winning when the conditions change: other random starts, another text, another analyzer and, finally, real hands. Each check catches a different kind of error.

1. **Repeat the search.** The same board searched twice can differ by about 0.5 points, so smaller gaps mean nothing. The last run’s best board scored −25.6 and −25.9 in two searches, which is a good sign. A winner should hold across at least 4–8 searches, which is what the deep stage does.
2. **Change the text.** Re-score the top layouts on a second, independent English text, such as MonkeyType quotes or Ian Douglas’s generated English. If the ranking flips, the winner was tuned to our blend rather than to English.
3. **Change the weights a little.** Re-score with the “soft” weight set. A winner that only wins at one exact weight setting is fragile.
4. **Check with other tools.** Enter the final layout into akl.gg and compare its same-finger, skipgram, roll and redirect figures with Gallium, chog-v2, Opal, Eclipse and Cure there. Hands Down was validated across four analyzers this way ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)). akl.gg won’t model Tetra’s stagger or alt-fingering, so expect it to understate Tetra; the useful check is that nothing looks badly off.
5. **Measure the hands.** Print the 1:1 hand-test sheet and note which shared keys feel natural to press with either finger, and how bad a full key-width reach-over feels. Those two answers set the sharing distance and reach cost, which decide the stagger.
6. **Type it.** Apsu’s top tip is to try what you make, because hidden same-finger pairs, awkward patterns and straining stretches often only show up when typing ([Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html)). The Keyboard layouts doc suggests learning in stages on MonkeyType: home row first, then the centre columns, the top row and the bottom row ([Keyboard layouts doc](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)). A few hours on the top two candidates will reveal more than any further tuning.

No analyzer measures adaptive keys, combos or home-row mods well, so the magic and adaptive rules in particular need checking by hand ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)).

**Tools for trying a layout before the hardware exists:**

- [Emulayout](https://emulayout.github.io/) shows stats for and lets you type on any layout, including layouts with Magic keys.
- [Keyboard Layout Tryout](https://keyboard-layout-try-out.pages.dev/) converts text so you can feel a layout’s patterns.
- [gfruit’s words filter](https://gfruit.github.io/typing/words-filter.html) and [MonkeyType fingermap](https://fingermap.monkeytype.com/) find practice words with chosen letter pairs or fingers, useful for drilling Tetra’s shared keys.
- [Cmini browser](https://cminibrowser.com/) holds the AKL bot’s layout database for cross-checking stats.

Getreuer expects at least a couple of months of daily practice, starting at about 30 minutes a day; he went from about 40 wpm after one month to 80 after a year ([Getreuer, alt layouts](https://getreuer.info/posts/keyboards/alt-layouts/)).

## Changes to make, ranked by impact

The two cheapest changes with the biggest effect are favouring inward rolls and capping the adaptive rules; both need a restart of the search, so they are best made together.

1. **Home-row pull (done).** Reach weight −0.25 brings the home row to 62%, inside the 61–64% of proven layouts. Already in the 15:18 run.
2. **Favour inward rolls.** Add a small penalty for outward rolls so inward rolls are preferred, aiming toward the 3:1 ratio Hands Down uses ([Hands Down Neu](https://sites.google.com/alanreiser.com/handsdown/home/hands-down-neu)). Effort: a weights change and a short test. Needs a restart.
3. **Cap the adaptive rules.** Keep about 8 adaptive swaps and the 7 Magic rules at most, each kept only if it clearly pays off, in line with the 5–8 rules adaptive-swap designs use ([adaptive swaps](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/)). Each rule is something you must learn, and the score doesn’t charge for that. Effort: a small code change. Needs a restart.
4. **Make alt-fingering realistic.** Charge a little each time a key is pressed by a different finger than the last time, so the score stops assuming a perfect choice of finger on every bigram. Effort: a moderate change to the scorer. Best done before the final deep search.
5. **Second-text check.** Re-score the top 3 layouts on MonkeyType quotes or Ian Douglas’s generated English and the soft weights. Effort: low, no restart; I can run it from saved results.
6. **Per-finger same-finger report.** Add each finger’s same-finger rate to the comparison, to check the pinky stays near zero and no finger passes 0.3%, the level the Hands Down designer says is noticeable ([Hands Down statistics](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics)). Effort: low.
7. **Hand test.** Print the 1:1 sheet and settle the sharing distance and reach-over cost. Effort: about 20 minutes of your time; it fixes the two biggest guesses in the scoring.
8. **Type the top two.** A few hours on MonkeyType each, before committing the board design. Effort: your time; the only true accuracy check.

**Suggested order:** let the current run finish its main stage (about 16:35), then make changes 2–4 and rerun, run checks 5 and 6 on the new winner, and do the hand test and typing before fixing the stagger in hardware.

## Sources

- [Logical Keyboard Layout Design](https://kbd.news/Logical-Keyboard-Layout-Design-1818.html), Apsu, Keyboard Builders’ Digest
- [Hands Down: statistics and analyzers](https://www.sites.google.com/alanreiser.com/handsdown/home/statistics), Alan Reiser
- [Hands Down Neu](https://sites.google.com/alanreiser.com/handsdown/home/hands-down-neu), Alan Reiser
- [Keyboard layouts doc, 3rd edition](https://docs.google.com/document/d/1_a5Nzbkwyk1o0bvTctZrtgsee9jSP-6I0q3A0_9Mzm0/)
- [Genkey documentation](http://www.semilin.dev/genkey/docs.html)
- [Adaptive swaps](https://personal-site-crt.pages.dev/posts/2026-05-18-keyboard-layout-adaptive-swaps/)
- [Layout Design Philosophy](https://edmondo-vault.pages.dev/2---Areas/Tech/Keyboards/Layout-Design-Philosophy) (search summary only; the full page did not load)
- [Layout optimization best practices: the corpus](https://drop.com/talk/140542/layout-optimization-best-practices-the-corpus-part-1)
- [Keyboard Layout Analysis: Creating the Corpus](https://zenodo.org/records/5501838), Ian Douglas
- Rival layouts’ letters and rules: [akl.gg](https://akl.gg/)
- [layouts.wiki: getting started](https://layouts.wiki/guides/start/intro/)
- [Getreuer: guide to alt layouts](https://getreuer.info/posts/keyboards/alt-layouts/)
- [Keyboard layouts doc, 3rd edition (current link)](https://docs.google.com/document/d/1W0jhfqJI2ueJ2FNseR4YAFpNfsUM-_FlREHbpNGmC2o): could not be read as text; the older link above was used
