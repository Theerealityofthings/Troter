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
| T21 | Every letter has one key again. One letter may move to a spare thumb key |
| T22 | Thumbs are priced together with the fingers, and Space is tried on both hands |
| T23 | Short stages that share rules more often: one hour instead of three |
| T24 | No letter beside Shift, because its capital would need the same thumb twice |
| T25 | A letter may sit beside Shift again if its capital is on a finger. Nothing sits beside Space. Same finger twice, same key twice and redirects cost much more |
| T26, T27 | A rule must earn 0.8 points. The night split into rounds with new random starts. A price for the hand opened wide |
| T28, T29 | A finger that rests on its key keeps it. A rule costs 1.2, and every result is checked on whole text |
| T30 to T32 | The same search with one price changed at a time, to see which prices decide the layout |
| T33 | A rule costs more the harder it is to live with. Four kinds of text in equal parts |
| T34, T35 | Other shapes of the board. Not written up yet |

The [write-up](../write-up/README.md#every-version) says what led to each version. T23 and T24 were stopped early.

On 23 December came the first page for the browser ([`app/`](../app/README.md)), with the same scorer inside it, and [one guide with every method](how-to-make-a-layout.md).

## Things I changed my mind about

| I thought | Then I found | So now |
|---|---|---|
| Column stagger and shared keys could be combined | With a full key width per finger, shared keys end up too far from one of them | Separate boards for each |
| Row and column stagger should each shift freely per key | Shifting single keys opens gaps that make shared keys harder to reach | Whole rows shift together |
| One thumb key per hand is enough | Three leave room for Enter, Shift and Magic | Three in a straight row |
| Inward rolls are better than outward ones | TypeGG's typists were equally fast both ways | Both count the same |
| Rolling and switching hands are about equal | Rolls were 24 to 27% faster in the TypeGG data | Rolls earn points |
| All rolls are good | Pinky and ring two rows apart is slower than switching hands | Each kind has its own price |
| More rules are always better | In one layout with 92 rules, the first ten earned 2.2 points each and the last ones 0.13 | A rule must earn at least 0.5 |
| Redirects must go as low as possible | Removing all of them would save 0.1 to 0.2 words per minute at 100 | They cost what was measured, plus a comfort margin |
| Redirects hardly matter | That left out typos. They come with 25% more typos and about 40% more stumbles | Typos count in their price |
| The analyzer counts everything | It kept only the 2,000 most common groups of three keys, which hid a fifth to a third of my redirects | Every group counts |
| A second key for a letter is a free gain | Its score came from knowing the next keys. Going by the last key alone, it was hardly ever used | One key per letter |
| Thumbs can be scored by themselves | A finger followed by its own hand's thumb is about 10% faster than by the other thumb | Thumbs and fingers are priced together |
| A rare capital makes a letter beside Shift fine | It is the same thumb twice every time, however rare it is | Its capital has to be on a finger key |
| Same finger twice hardly matters if a neighbor can take a key | Full Troter EN then had more than twice as much of it as chog-v2, and people won't take the better finger every time | It costs eight times as much, and more above 0.25% |
| Longer stages find more | The best layout stopped improving after 10 of 65 minutes, then gained 2 points in 2 minutes when rules were shared | Short stages, shared often |
| A better score means faster typing | Against real typing times, a point is worth a fifth to a third of the time it stands for. The rest is comfort, by my own judgment | Speed and comfort get looked at separately |
| The same result twice means it is stable | The rounds began from the same layouts and left little to chance | New random starts, and text the search never saw |
