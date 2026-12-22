# What typing really costs (TypeGG data, 22 Dec 2026)

Source: TypeGG public typing data, tgg.akl.gg (CC0). The data itself is not in this repository.
34 typist-layouts with known fingering (26 not QWERTY), 41 million timed key presses. Every person counts equally. The same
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
- T14 does not have these yet: fading long runs, the roll after a same-finger pair, same finger with 2 between. Of the last,
  the T14 test has 4.7% of presses, T13's 3.4%, the six references 3.6 to 4.9%.
- For T15: count these three over the typed keys.
