# What typing really costs (TypeGG data, 22 Dec 2026)

Source: TypeGG public typing data, tgg.akl.gg (CC0). The data itself is not in this repository.
34 combinations of a typist and a layout with known fingering, from 32 people (26 of the 34 not QWERTY), 41 million timed key presses. Every person counts equally. The same
three letters are compared across layouts (typist and letter-triple effects removed), so common words can't favour rolls.
In % of a typist's middle key time (73 ms for the middle typist); the range is a 95% bootstrap over people.

| | all | not QWERTY |
|---|---|---|
| Two fingers of one hand (roll) against two hands | -24 (-28..-20) | -27 (-30..-23) |
| that pair, pinky and ring | +10 (6..15) | +13 (5..21) |
| that pair, one row apart | +11 (9..13) | +9 (7..11) |
| that pair, two rows apart | +16 (13..19) | +20 (14..25) |
| Same finger pair | +44 (32..55) | +47 (36..57) |
| Same finger, one key between | +14 (11..16) | +14 (12..17) |
| Redirect | +19 (16..21) | +21 (18..26) |
| Third key of a one-hand roll | +8 (5..13) | +7 (3..9) |
| Distance from home, per key width | 0 (-2..2) | -4 (-7..-1) |

Whole three-letter sequences, same letters: rolls 14% faster than alternation, one-hand rolls 10-17%, redirects 2-4% (not
clearly different from alternation), same-finger sequences 14-16% slower.
Rolls are faster for 31 of 34 typist-layouts, with no trend between 70 and 221 wpm.
Same-finger pairs rescued by another finger (10 typists): 12% slower than a pair on two hands, 31% slower than a roll.
Limits: speed is not comfort; volunteers on ordinary row-staggered keyboards; fingering is the site's reconstruction;
eight typist-layouts are QWERTY.

## Do the costs affect each other? (22 Dec, same data and method, % of a key press)

| Letters after each other | all | not QWERTY |
|---|---|---|
| 1st roll step on a hand | -26 (-29..-22) | -27 (-30..-22) |
| 2nd in a row, same direction | -20 (-25..-16) | -22 (-28..-18) |
| 3rd | -16 (-23..-12) | -22 (-30..-16) |
| 4th | -11 (-15..-8) | -15 (-20..-9) |
| 5th and later | -10 (-16..-3) | -4 (-28..17) |
| change of direction (redirect), on top | +16 (12..20) | +17 (13..25) |
| same finger, 2 keys between | +7 (6..8) | +6 (5..8) |

- A roll right after a same-finger pair loses 15 (11..20) of its gain. After a scissor it loses nothing measurable.
- Average per key: switching every key 0; 2 keys per hand -13; 3 keys -15; 4 keys -16; 5 keys -15; 3 keys with a redirect -10.
  So a hand gains most of it with 2 keys, and nothing more after 3 or 4.
- Search version T14 did not have these: fading long runs, the roll after a same-finger pair, same finger with 2 between. Of the last,
  the T14 test has 4.7% of presses, T13's 3.4%, the six references 3.6 to 4.9%.
- They were added in T15.

## Typos and stumbles (22 Dec, for search version T19)

28 combinations of a typist and a layout from 27 people, 26 million letter presses, 332,000 typos. Against switching hands, 95% range over people.
A stumble is a press that takes over twice as long as usual. Typos are 1.17% of presses, stumbles 7.2%. One typo costs about 9.3 key presses (7 to 11).

| Movement | Time, % of a key press | Typos | Stumbles |
|---|---|---|---|
| Roll, same row | -24.5 (-30..-19) | -6% (-11..-1) | -9% (-22..9) |
| Roll, one row apart | -14 (-20..-9) | -1% | +27% (10..46) |
| Roll, two rows apart | -11.5 | -4% | +74% |
| Pinky and ring, on top of that | +2 | +9% | +53% |
| Same finger pair | +35 (27..47) | +38% (22..54) | +314% |
| Same finger, one key between | +10 (6..13) | +20% (14..27) | +16% (4..27) |
| Redirect | +20 (15..25) | +25% (19..30) | +42% (25..57) |
| Redirect without the index, on top | +15 (10..22) | +19% (-2..41) | +109% (70..171) |
| Third key of a one-hand roll | +6 (2..10) | +19% (11..26) | +37% (23..53) |

With only the typists who don't use QWERTY, a redirect is +21 / +26% / +51%.

## Which rolls help? (22 Dec, for search version T18)

![Time saved by each kind of roll](../images/roll-savings.png)

Time against switching hands, % of a key press (95% range). Negative is faster.

| Fingers | Same row | One row apart | Two rows apart |
|---|---|---|---|
| Pinky and ring | -20 (-29..-11) | +8 (-2..18) | +36 (23..49) |
| Pinky and middle | -17 (-23..-11) | -4 (-10..3) | +11 (0..21) |
| Pinky and index | -16 (-19..-12) | -13 (-19..-8) | 0 (-12..14) |
| Ring and middle | -26 (-31..-21) | -6 (-13..2) | +19 (9..34) |
| Ring and index | -15 (-19..-10) | -6 (-11..-1) | -9 (-17..-1) |
| Middle and index | -22 (-27..-17) | -11 (-17..-6) | -5 (-12..2) |

The score uses these after pulling the thinly measured ones toward what their finger pair and row change predict.

- Rolls don't seem to help less in layouts that roll more, though 34 is too few to be sure.
- Removing every redirect from T17's best layouts would save about 0.1 to 0.2 words per minute at 100.

## Thumbs and fingers of one hand (22 Dec, for search version T22)

31 people, 13 million presses around Space. Some of them press it with the left thumb and some with the right, so the same letters can be compared on the thumb's hand and on the other. Made with [`thumb_times.py`](thumb_times.py).

| Movement | Time, % of a key press (95% range) | Price per 1% |
|---|---|---|
| Index, then its own thumb, against the other thumb | -11 (-17..-5) | +2.6 |
| Middle | -11 (-16..-6) | +2.5 |
| Ring | -10 (-15..-5) | +2.2 |
| Pinky | -5 (-10..0) | +1.2 |
| Thumb, then its hand on the home or top row | -5 (-9..0) | +1.0 |
| Thumb, then its hand on the bottom row | +2 (-2..8) | -0.5 |
| Roll outward, then back to the thumb | +6 (0..13) | -1.6 |
| Finger, its own thumb, same finger: on top of the usual cost | +8 (3..13) | -2.0 |
| Letters before and after Space on one hand, two fingers | +12 (10..15) | -3.0 |
| Thumb, then a roll on its hand | +10 (0..21) | -1.2, half of it |

The letters before and after Space cost the same whichever thumb types it. Only Space could be measured, on ordinary keyboards where both thumbs reach one Space bar.

## Does the score say how fast people type? (24 Dec)

The same words, typed by different people on 17 layouts: is a word slower where the scorer charges more? 1 would mean a point costs exactly the time it stands for.

| Part of the score | Everyone | Without QWERTY |
|---|---|---|
| Rolls | 0.94 ± 0.11 | 1.07 ± 0.10 |
| One key between | 0.78 ± 0.12 | 0.78 ± 0.25 |
| Redirects | 0.34 ± 0.02 | 0.39 ± 0.05 |
| Same finger twice | 0.11 ± 0.05 | 0.20 ± 0.04 |
| Scissors and stretches | 0.19 ± 0.10 | 0.52 ± 0.37 |
| Key places, mostly reach | −1.04 ± 0.50 | −0.84 ± 0.30 |
| The whole score | 0.19 ± 0.07 | 0.33 ± 0.04 |

26 typists and layouts, 4,371 words. The ± is one standard error, from leaving out one layout at a time. Clean words only, so no typos. What it means is in the [write-up](../write-up/README.md#does-the-score-say-how-fast-people-type), and the code in [`score-check/`](score-check/): run `1_words.py`, `2_costs.py` and `3_fit.py` in that order.

## Getting the data

| Data | Where | Terms |
|---|---|---|
| TypeGG contributions | https://tgg.akl.gg | CC0 |
| 136M Keystrokes | https://userinterfaces.aalto.fi/136Mkeystrokes/ | Research and non-commercial use, with attribution |
| How We Type | https://userinterfaces.aalto.fi/how-we-type/ | The page says it is open for anyone to use. Check the license on its Zenodo record |
