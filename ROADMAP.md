# Troter's roadmap

Roughly in order. Boxes are ticked only when something is really finished.

## 1. Full Troter EN: the first layout

- [x] Measure what rolls, redirects and same-finger moves really cost, from public typing data
- [x] Give every kind of roll and redirect its measured price (search version 18)
- [x] Count typos and stumbles too, not only time
- [x] Write Troter's own scorer, and check it against mana2
- [x] Price thumbs together with the fingers, measured around Space
- [x] Stop a letter beside Shift from needing the same thumb twice for its capital
- [x] Get same finger twice and same key twice much lower
- [x] Check the score against real typing times
- [ ] Search with the measured times as prices, and compare
- [ ] Price what happens when a hand comes back after one key on the other hand
- [ ] Run the newest search version in full
- [ ] Check the finalists on six texts, two of them never used in the search
- [ ] Decide how much redirects matter for comfort, beyond speed
- [ ] Decide how many rules are worth learning, for example 10, 20 or 28
- [x] A page to type on it with an ordinary keyboard, rules included
- [ ] Try the result by hand: type on it for a few weeks before calling it final
- [ ] Look at stenography-style chords as an option, triggered by letter pairs that rarely occur

## 2. Share it

- [x] Put a full [write-up](write-up/README.md) of the work so far on GitHub
- [x] Collect every method in one guide: [how to make a layout](docs/how-to-make-a-layout.md)
- [ ] Update it with the final layout, and share it with the AKL community
- [ ] Enter the layout on akl.gg and compare the numbers with other analyzers

## 3. Troter: layouts for any keyboard, in any language

The scorer already reads the keyboard from a file. The search doesn't yet.

Each layout is named after what makes it different ([how names work](README.md#how-layouts-are-named)).

Today Troter knows one board and one language, and runs from a terminal.

- [ ] Column-stagger keyboards
- [ ] Ordinary keyboards and other sizes
- [x] A first page that scores, changes and generates layouts in the browser
- [ ] Turn it into an app anyone can run
- [ ] Settings for missing fingers, comfort, weights, techniques and the number of rules
- [ ] Any other shape, including one you draw yourself, or let it suggest one
- [ ] Any language: other alphabets, accents, and text to learn from
