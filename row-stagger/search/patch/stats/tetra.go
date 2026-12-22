package stats

import (
	"math"
	"os"
	"strconv"

	"codeberg.org/zakkkk/mana2/core"
)

// T6 (21 Dec): every cover that rescues a same finger pair costs at least this much reach x helper
// weight (1.0 = a full key width with an index or middle finger = a quarter of a same finger pair;
// the default 2.0 = half a same finger pair, the top of the filmed typists' range),
// however short the reach. Without it the search stacked common letters in one column (u i m on
// the right index: 1.16% same finger pairs before covers) and leaned on covers to rescue them.
// Filmed typists' own covers cost 0.08 of a same finger pair (up to 0.45), but they cover only
// where it is easy. TETRA_COVER_FLOOR overrides (0 = no floor, the T5 behaviour).
var coverFloor = func() float64 {
	if v, err := strconv.ParseFloat(os.Getenv("TETRA_COVER_FLOOR"), 64); err == nil {
		return v
	}
	return 2.0
}()

func coverReach(e escape) float64 { return math.Max(e.reach*e.h, coverFloor) }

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

// Escapes from a same finger pair: each way to press one of its two keys with another finger
// while the own finger presses the other key.
//
//	reach: core.AltReach of the alt press (0 = the alt finger sits right over the key, 1 = a
//	       full key width away); row stagger shortens it, splay moves the helper's natural spot
//	t:     its stacking share (BoardKey.AltStack): 0 for keys staggered at least 1/4 key toward
//	       the helper, rising to 1 for a key in its own column. For same finger BIGRAMS (strict) a slide
//	       never stacks (the own finger's other key is a full column away, see core.SlideOK).
//	       Stacking is possible but awkward, so that share is charged as most of a same finger
//	       press (the ksfb / ksfs stats); the rest as an ordinary alt press (rsfbw / rsfsw).
//	h:     the helper finger's weight relative to the key's own finger (a pinky covering for
//	       the ring costs 2.5 / 1.3 = 1.9x; a thumb reaching up counts like the own finger)
//
// The escape a typist uses is the cheapest one, at the score's first-band rates (an alt press
// at full reach = a quarter of a same finger pair, a stacking press = two-thirds).
//
//	c:     for a thumb, the chance that it is needed for its own keys (Space, Shift, Magic...)
//	       right before or after, as a share of the same finger pair's cost (a same thumb pair
//	       each time: tsfbw). An escape that would cost more than the same finger pair itself is
//	       not one: the typist just uses the same finger.
type escape struct{ reach, t, h, c float64 }

func escapeCost(e escape) float64 { return (1-e.t)*0.25*coverReach(e) + e.t*2.0/3 + e.c }

// first-band weights: same finger pairs / skips (usfbw / usfsw) and alt reach (rsfbw / rsfsw)
func sfRates(strict bool) (sf, r float64) {
	if strict {
		return 12, 6
	}
	return 5, 2.4
}

func bestEscape(board *core.Board, ngram core.Bigram, strict bool) (escape, bool) {
	var best escape
	found := false
	wsfb := board.WeightedSfb(ngram)
	rateSF, _ := sfRates(strict)
	for side := 0; side < 2; side++ {
		k, other := ngram[side], ngram[1-side]
		key := (*board)[k]
		for i, dd := range key.AltDist {
			e := escape{core.AltReach(dd) * board.AltRowGap(k, other), key.AltStack[i],
				core.HelperPenalty(key.AltFingers[i], key.Finger) / core.FingerPenalty(key.Finger), 0}
			if strict && board.SlideOK(k, other) {
				e.t = 0
			}
			if wsfb > 0 {
				e.c = core.ThumbBusyCost(key, key.AltFingers[i]) * 12 / (rateSF * wsfb)
			}
			if !found || escapeCost(e) < escapeCost(best)-1e-12 {
				best, found = e, true
			}
		}
	}
	if found && escapeCost(best) >= 1 {
		return best, false
	}
	return best, found
}

// thumb pairs are scored by their own stats (tsfb / tsfs below), not mixed into the finger ones
func isFingerSfb(board *core.Board, ngram core.Bigram) bool {
	return board.IsSfb(ngram) && !(*board)[ngram[0]].IsThumb()
}

func isThumbSfb(board *core.Board, ngram core.Bigram) bool {
	return board.IsSfb(ngram) && (*board)[ngram[0]].IsThumb()
}

// a finger same finger pair and its cheapest escape (ok = false: no finger can take either key)
func fingerSfbEscape(board *core.Board, ngram core.Bigram, strict bool) (isSfb bool, e escape, ok bool) {
	if !isFingerSfb(board, ngram) {
		return false, escape{}, false
	}
	e, ok = bestEscape(board, ngram, strict)
	return true, e, ok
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
		sfb, _, ok := fingerSfbEscape(board, ngram, strict)
		return boolToF(sfb && !ok) * 100
	})
	addAltStat("usfbw", "usfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, _, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || ok {
			return 0
		}
		return board.WeightedSfb(ngram)
	})
	// escaped same finger pairs, counted by their non-stacking share
	addAltStat("asfb", "asfs", "Altable SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, e, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || !ok {
			return 0
		}
		return (1 - e.t) * 100
	})
	addAltStat("rsfb", "rsfs", "Alt reach SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, e, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || !ok {
			return 0
		}
		return 100 * e.reach
	})
	// stacking share of escaped same finger pairs
	addAltStat("ksfb", "ksfs", "Stacked alt SF", false, true, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, e, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || !ok {
			return 0
		}
		return e.t * 100
	})
	addAltStat("ksfbw", "ksfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, e, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || !ok {
			return 0
		}
		return e.t * board.WeightedSfb(ngram)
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
	// escaped same finger pairs cost up to half a same finger pair at full reach, scaled by how
	// far the helper has to reach (stagger and splay set that) and by the helper finger's weight
	addAltStat("rsfbw", "rsfsw", "Weighted", true, false, func(board *core.Board, ngram core.Bigram, strict bool) float64 {
		sfb, e, ok := fingerSfbEscape(board, ngram, strict)
		if !sfb || !ok {
			return 0
		}
		rateSF, rateR := sfRates(strict)
		w := board.WeightedSfb(ngram)
		return (1-e.t)*0.5*coverReach(e)*w + e.c*w*rateSF/rateR
	})
	// alt presses outside same finger pairs (a neighbour taking a key to avoid a stretch or a
	// scissor, e.g. p then o with the ring taking o), same rate as rsfbw. Computed with the
	// fingering actually used.
	bigramStat{
		Id:           "xcov",
		GetStat:      func(board *core.Board, ngram core.Bigram) float64 { return board.CoverCost(ngram) },
		ViewingName:  "Covers (no SF)",
		Visible:      true,
		IsPercentage: false,
	}.add()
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
				// splay: measured from where finger f naturally lands at this key's row
				dx := float64(key.EffX(f) - h.X)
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

// Tetra: full scissor (AKL definition, core.IsFullScissor). Neighbouring fingers on one hand, one
// key on the top row and one on the bottom row, with the SHORTER finger on the top row and the
// longer one curled to the bottom. Recommended AKL layouts sit at about 0.03-0.10% of bigrams.
func init() {
	bigramStat{
		Id: "fullscissor",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return boolToF(board.IsFullScissor(ngram)) * 100
		},
		ViewingName:  "Full scissor",
		Visible:      true,
		IsPercentage: true,
	}.add().getSkipgramStatWithName("fullscissors").add()
}
