# Troter's history

All of it happened in December 2026.

## Troter, version by version

These are versions of the program. All of them worked on one layout, for Tetra, in English.

Scores can't be compared between rows, because the prices behind them changed. The full notes are in [`CHANGES.txt`](../row-stagger/search/CHANGES.txt).

| Version | What was new |
|---|---|
| T3, T4 | Letters, rules and stagger searched together on one keyboard model |
| T5 | Shift gives punctuation keys a second symbol. First costs from the 136M data |
| T6 | Alternate fingers cost something. Earlier they were nearly free, so the search leaned on them too much |
| T7 | Full code review. Eleven fixes |
| T8 | One board only: half-key stagger on both rows. A separate typing simulator checks every result |
| T9 | Nothing held in place, no limit on rules, new mixed text |
| T10 | Rules for the first letter of a word |
| T11 | Mirrored letters on the thumbs, families of similar swaps. First winner picked across several texts |
| T12 | Magic can type several letters. Hold Magic for a capital |
| T13 | A Magic phrase may not replace typing that already works |
| T14 | Rolls measured from TypeGG's typists. Until then they were worth almost nothing in the score |
| T15 | Word pairs: two keys held together type a common word |
| T16 | Every rule must earn its place. Awkward moves cost more |
| T17 | Redirects pushed toward Gallium's level |
| T18 | Each kind of roll earns what it was measured to save. Stopped part-way when T19 was ready |
| T19 | Redirects are priced with the typos they cause, and held nearer Gallium's level |
| T20 | Troter's own scorer replaces mana2: 12 to 15 times faster, and it counts every group of three keys |

T17 was still running when this page was written. In its second stage its best layout went from 33.6 to 34.5 points on T17's own scale.

## Things we changed our minds about

| We thought | Then we found | So now |
|---|---|---|
| Column stagger and shared keys could be combined | With a full key width per finger, shared keys end up too far from one of them | Separate boards for each |
| Row and column stagger should each shift freely per key | Shifting single keys opens gaps that make shared keys harder to reach | Whole rows shift together |
| One thumb key per hand is enough | Three leave room for Enter, Shift and a mirrored letter | Three in a straight row |
| Inward rolls are better than outward ones | TypeGG's typists were equally fast both ways | Both count the same |
| Rolling and switching hands are about equal | Rolls were 24 to 27% faster in the TypeGG data | Rolls earn points |
| All rolls are good | Pinky and ring two rows apart is slower than switching hands | Each kind has its own price |
| More rules are always better | In one layout with 92 rules, the first ten earned 2.2 points each and the last ones 0.13 | A rule must earn at least 0.5 |
| Redirects must go as low as possible | Removing all of them would save 0.1 to 0.2 words per minute at 100 | They cost what was measured, plus a comfort margin |
| Redirects hardly matter | That left out typos. They come with 25% more typos and about 40% more stumbles | Typos count in their price |
| The analyzer counts everything | It kept only the 2,000 most common groups of three keys, which hid a fifth to a third of our redirects | Every group counts |
