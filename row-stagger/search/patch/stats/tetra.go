package stats

import (
	"math"

	"codeberg.org/zakkkk/mana2/core"
)

// Tetra alt-fingering stats.
//
// A key may list a second finger in the layout's "altFingermap". A same finger
// bigram is "altable" when at least one of its two keys can be pressed by its
// alt finger instead, so the two presses land on different fingers. It is
// "unaltable" when neither key has an alt finger: the only way to type it is a
// real same finger motion.
//
// Suggested weights: set sfb and sfbw to 0, weight usfbw harder than the stock
// sfbw, and give asfb a small penalty for the cost of reaching with the alt finger.

// altClass sorts the ways a same finger pair can be escaped with a neighbouring finger
// (either key pressed by one of its alt fingers while the own finger presses the other key):
//   ok:   comfortable escapes, as core.AltReach values (0..1): every key staggered at least
//         1/4 key toward the alt finger (AltDist <= AltStackMM) and, for same finger BIGRAMS
//         (strict), a longer reach-over when the own finger's other key is in another column
//         (the index slide; see core.AltOK)
//   long: only a long reach-over is possible: for bigrams the two fingers stack in one column,
//         for SKIPGRAMS the key is a column away (with a key in between the own finger would
//         normally just move). Possible but awkward, so it is charged most of a same finger
//         press (the ksfb / ksfs stats).
func altClass(board *core.Board, ngram core.Bigram, strict bool) (ok []float64, long bool) {
	for side := 0; side < 2; side++ {
		k, other := ngram[side], ngram[1-side]
		key := (*board)[k]
		for i, dd := range key.AltDist {
			if dd <= core.AltStackMM || (strict && board.AltOK(k, i, other)) {
				ok = append(ok, core.AltReach(dd))
			} else {
				long = true
			}
		}
	}
	return ok, long
}

// thumb pairs are scored by their own stats (tsfb / tsfs below), not mixed into the finger ones
func isFingerSfb(board *core.Board, ngram core.Bigram) bool {
	return board.IsSfb(ngram) && !(*board)[ngram[0]].IsThumb()
}

func isThumbSfb(board *core.Board, ngram core.Bigram) bool {
	return board.IsSfb(ngram) && (*board)[ngram[0]].IsThumb()
}

func isAltableSfb(board *core.Board, ngram core.Bigram, strict bool) bool {
	if !isFingerSfb(board, ngram) {
		return false
	}
	ok, _ := altClass(board, ngram, strict)
	return len(ok) > 0
}

// same finger pair that only a long (stacking / column-away) reach-over can escape
func isLongSfb(board *core.Board, ngram core.Bigram, strict bool) bool {
	if !isFingerSfb(board, ngram) {
		return false
	}
	ok, long := altClass(board, ngram, strict)
	return len(ok) == 0 && long
}

func isUnaltableSfb(board *core.Board, ngram core.Bigram, strict bool) bool {
	if !isFingerSfb(board, ngram) {
		return false
	}
	ok, long := altClass(board, ngram, strict)
	return len(ok) == 0 && !long
}

// How hard the easiest comfortable alt escape from a same finger pair is: 0 = the alt finger
// sits right over one of the keys, 1 = it has to reach a full key width.
func altReachOf(board *core.Board, ngram core.Bigram, strict bool) float64 {
	ok, _ := altClass(board, ngram, strict)
	best := 2.0
	for _, r := range ok {
		if r < best {
			best = r
		}
	}
	if best > 1 {
		return 1
	}
	return best
}

// bigram version (strict: no finger stacking) and skipgram version (only keys within 1/4-key stagger reach)
func addAltStat(id, skipId, name string, sub, pct bool, f func(*core.Board, core.Bigram, bool) float64) {
	bigramStat{
		Id:           id,
		GetStat:      func(board *core.Board, ngram core.Bigram) float64 { return f(board, ngram, true) },
		ViewingName:  name,
		IsSubStat:    sub,
		Visible:      true,
		IsPercentage: pct,
	}.add()
	bigramStat{
		Id:           id + "_skip",
		GetStat:      func(board *core.Board, ngram core.Bigram) float64 { return f(board, ngram, false) },
		ViewingName:  name,
		IsSubStat:    sub,
		Visible:      true,
		IsPercentage: pct,
	}.getSkipgramStatWithName(skipId).add()
}

func init() {
	addAltStat("usfb", "usfs", "Unaltable SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		return boolToF(isUnaltableSfb(board, ngram, strict)) * 100
	})
	addAltStat("usfbw", "usfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		if !isUnaltableSfb(board, ngram, strict) {
			return 0
		}
		return board.WeightedSfb(ngram)
	})
	addAltStat("asfb", "asfs", "Altable SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		return boolToF(isAltableSfb(board, ngram, strict)) * 100
	})
	addAltStat("rsfb", "rsfs", "Alt reach SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		if !isAltableSfb(board, ngram, strict) {
			return 0
		}
		return 100 * altReachOf(board, ngram, strict)
	})
	addAltStat("ksfb", "ksfs", "Stacked alt SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		return boolToF(isLongSfb(board, ngram, strict)) * 100
	})
	addAltStat("ksfbw", "ksfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		if !isLongSfb(board, ngram, strict) {
			return 0
		}
		return board.WeightedSfb(ngram)
	})
	// same THUMB pairs and skips (Tetra thumbs: Shift, Magic, Enter, Space and a thumb letter),
	// weighted by distance like finger ones (mana2 counts a thumb like a pinky, x2.5), kept apart
	// from the finger stats so their progressive thresholds stay tuned to the fingers
	addAltStat("tsfb", "tsfs", "Thumb SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		return boolToF(isThumbSfb(board, ngram)) * 100
	})
	addAltStat("tsfbw", "tsfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		if !isThumbSfb(board, ngram) {
			return 0
		}
		return board.WeightedSfb(ngram)
	})
	// altable same finger pairs cost up to half an unaltable one, scaled by how far the alt
	// finger has to reach (row stagger shortens the reach)
	addAltStat("rsfbw", "rsfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		if !isAltableSfb(board, ngram, strict) {
			return 0
		}
		return 0.5 * altReachOf(board, ngram, strict) * board.WeightedSfb(ngram)
	})
}

// Tetra reach: how far a key is from the resting (home) key of the finger that
// presses it. A shared key counts with whichever allowed finger is closer.
// Value per keystroke = distance in u (19.05 mm) x 100, summed over the corpus.
func homeKeyOf(board *core.Board, finger int) (core.PhysicalCoordinate, bool) {
	// home = the home-row key of this finger closest to the same hand's middle finger
	mid := 2
	if finger >= 5 {
		mid = 7
	}
	var midPos core.PhysicalCoordinate
	foundMid := false
	for _, k := range *board {
		if k.BoardCoord.Row == 1 && k.Finger == mid {
			midPos = k.PhysicalCoord
			foundMid = true
			break
		}
	}
	best := -1.0
	var out core.PhysicalCoordinate
	for _, k := range *board {
		if k.BoardCoord.Row != 1 || k.Finger != finger {
			continue
		}
		d := 0.0
		if foundMid {
			dx := float64(k.PhysicalCoord.X - midPos.X)
			dy := float64(k.PhysicalCoord.Y - midPos.Y)
			d = dx*dx + dy*dy
		}
		if best < 0 || d < best {
			best = d
			out = k.PhysicalCoord
		}
	}
	return out, best >= 0
}

func init() {
	monogramStat{
		Id:           "reach",
		ViewingName:  "Reach",
		Visible:      true,
		IsPercentage: false,
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			key := (*board)[ngram[0]]
			if key.Finger == 4 || key.Finger == 5 {
				return 0 // thumbs: see thumbreach
			}
			fingers := append([]int{key.Finger}, key.AltFingers...)
			best := -1.0
			for _, f := range fingers {
				h, ok := homeKeyOf(board, f)
				if !ok {
					continue
				}
				dx := float64(key.PhysicalCoord.X - h.X)
				dy := float64(key.PhysicalCoord.Y - h.Y)
				d := dx*dx + dy*dy
				if best < 0 || d < best {
					best = d
				}
			}
			if best < 0 {
				return 0
			}
			return 100 * math.Sqrt(best)
		},
	}.add()
}

// Tetra thumb reach: how far a thumb keystroke is from the middle key of its thumb row (the
// thumb's resting key, the one the sculpted outer thumb caps curve toward). Same units as reach.
func init() {
	monogramStat{
		Id:           "thumbreach",
		ViewingName:  "Thumb reach",
		Visible:      true,
		IsPercentage: false,
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			key := (*board)[ngram[0]]
			if !key.IsThumb() || !key.HasThumbHome {
				return 0
			}
			dx := float64(key.PhysicalCoord.X - key.ThumbHome.X)
			dy := float64(key.PhysicalCoord.Y - key.ThumbHome.Y)
			return 100 * math.Sqrt(dx*dx+dy*dy)
		},
	}.add()
}

// Hand balance: share of non-thumb keystrokes on each hand (percent).
func init() {
	for _, side := range []struct {
		id   string
		name string
		left bool
	}{{"lefthand", "Left hand", true}, {"righthand", "Right hand", false}} {
		s := side
		monogramStat{
			Id:           s.id,
			ViewingName:  s.name,
			Visible:      true,
			IsPercentage: true,
			GetStat: func(board *core.Board, ngram core.Monogram) float64 {
				key := (*board)[ngram[0]]
				if key.Finger == 4 || key.Finger == 5 {
					return 0
				}
				return 100 * boolToF((key.Finger <= 4) == s.left)
			},
		}.add()
	}
}

// Tetra: finger usage counted with the fingering actually used. The stock
// finger-usage stat charges every key to its own finger; with alt fingering the
// finger next door sometimes presses it. This counts the second key of every bigram
// under the chosen fingering, which gives each finger's share of keystrokes.
func init() {
	for _, fd := range []struct {
		id string
		f  int
	}{{"afu-LP", 0}, {"afu-LR", 1}, {"afu-LM", 2}, {"afu-LI", 3},
		{"afu-RI", 6}, {"afu-RM", 7}, {"afu-RR", 8}, {"afu-RP", 9}} {
		x := fd
		bigramStat{
			Id:           x.id,
			ViewingName:  "Finger use " + x.id[4:],
			Visible:      false,
			IsPercentage: true,
			GetStat: func(board *core.Board, ngram core.Bigram) float64 {
				return 100 * boolToF((*board)[ngram[1]].Finger == x.f)
			},
		}.add()
	}
}

// Tetra: full scissor (AKL definition). Neighbouring fingers on one hand, one key on the
// top row and one on the bottom row, with the SHORTER finger on the top row and the
// longer one curled to the bottom (finger length: pinky < ring = index < middle).
// Recommended AKL layouts sit at about 0.03-0.10% of bigrams.
func fingerLength(f int) int {
	if f >= 5 {
		f = 9 - f
	}
	switch f {
	case 0:
		return 1
	case 1, 3:
		return 2
	case 2:
		return 3
	}
	return 0
}

func isFullScissor(board *core.Board, ngram core.Bigram) bool {
	a := (*board)[ngram[0]]
	b := (*board)[ngram[1]]
	if a.Finger == 4 || a.Finger == 5 || b.Finger == 4 || b.Finger == 5 {
		return false
	}
	if (a.Finger <= 4) != (b.Finger <= 4) {
		return false
	}
	d := a.Finger - b.Finger
	if d != 1 && d != -1 {
		return false
	}
	ra, rb := a.BoardCoord.Row, b.BoardCoord.Row
	if !((ra == 0 && rb == 2) || (ra == 2 && rb == 0)) {
		return false
	}
	top, bot := a, b
	if ra == 2 {
		top, bot = b, a
	}
	return fingerLength(top.Finger) < fingerLength(bot.Finger)
}

func init() {
	bigramStat{
		Id: "fullscissor",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return boolToF(isFullScissor(board, ngram)) * 100
		},
		ViewingName:  "Full scissor",
		Visible:      true,
		IsPercentage: true,
	}.add().getSkipgramStatWithName("fullscissors").add()
}
