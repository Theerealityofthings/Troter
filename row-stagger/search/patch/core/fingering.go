package core

import (
	"math"
	"os"
	"strconv"
)

// Tetra: shared-key fingering.
//
// A key with HasAlt can be pressed by its own finger or by one of its AltFingers. For every
// bigram, skipgram and trigram the scorer picks the fingering a typist would use: the one
// that costs least by the same weights the score uses (first band of each weight in
// weights.toml). All finger-based stats are then computed with that fingering. The
// shared-key stats themselves (usfb/asfb and friends) keep looking at the board as defined.
//
// Bigrams may use another finger whenever that is cheaper overall (to escape a same finger
// pair, or a stretch or scissor: e.g. p then o, with the ring taking o). Covers outside same
// finger pairs are charged by the xcov stat. Skipgrams and trigrams only switch to escape
// same finger use, as before.

var keepOriginalFingering = map[string]bool{
	"usfb": true, "usfbw": true, "asfb": true,
	"usfs": true, "usfsw": true, "asfs": true,
	"rsfb": true, "rsfbw": true, "rsfs": true, "rsfsw": true,
	"ksfb": true, "ksfbw": true, "ksfs": true, "ksfsw": true,
	"tsfb": true, "tsfbw": true, "tsfs": true, "tsfsw": true,
}

// Alt-finger distance scale: an alt finger whose home column is AltNearMM or closer to
// the key is as easy as a shared key; the cost rises linearly to the full reach-over
// cost at AltFarMM (one key width). Row stagger shortens these distances.
const AltNearMM = 4.0
const AltFarMM = 17.0

// Tetra T5 (21 Dec, the user's observation): rescuing a same finger pair whose two keys are on the TOP
// and BOTTOM rows is easier than one that involves the home row: with the own finger curled down to the
// bottom row (or stretched up to the top) the helper's fingertip has room to pass over it. The alt reach
// of such a rescue counts AltRowGapFactor of its distance cost. A judgment call: typing-time data has no
// finger information to measure it. TETRA_ALT_ROWGAP=1 turns it off.
var AltRowGapFactor = func() float64 {
	if os.Getenv("TETRA_ALT_ROWGAP") == "1" {
		return 1.0
	}
	return 0.75
}()

// AltRowGap: the factor for an alt press on key k while the key's own finger presses other.
func (board Board) AltRowGap(k, other KeyIndex) float64 {
	a, b := board[k], board[other]
	if a.IsThumb() || b.IsThumb() {
		return 1.0
	}
	ra, rb := a.BoardCoord.Row, b.BoardCoord.Row
	if (ra == 0 && rb == 2) || (ra == 2 && rb == 0) {
		return AltRowGapFactor
	}
	return 1.0
}

// AltReach returns 0 for an alt press right over the alt finger, rising to 1 at one key width.
func AltReach(dist float32) float64 {
	f := (float64(dist) - AltNearMM) / (AltFarMM - AltNearMM)
	if f < 0 {
		return 0
	}
	if f > 1 {
		return 1
	}
	return f
}

// Finger stacking: an alt press on a key that is staggered less than 1/4 key (StackClearMM)
// toward the helper crowds the key's own finger when that finger is still in the key's column
// (pressing the other key of a same finger pair there), and a same finger skip has time to
// move the own finger instead. Such a press costs a growing share of two-thirds of a same
// finger press (ksfbw / ksfsw): none at 1/4 key, all of it for a key in its own column
// (BoardKey.AltStack, set at load time from where the key sits). A slide, where the own
// finger's other key is a full column away (OtherColumnU), never crowds.
// T6 (21 Dec): the stacking share now fades out over HALF a key (8.5 mm), not a quarter: at 1/4 key the
// helper still half-overlaps the key's own finger (half-stacked); only at 1/2 key does the key sit evenly
// between the two fingers. A straight-line fade between the two cases we are sure of (in the column =
// stacked, half a key over = clear); a judgment, not a measurement. TETRA_STACK_CLEAR_MM overrides
// (4.25 = the T5 rule).
var StackClearMM = func() float64 {
	if v, err := strconv.ParseFloat(os.Getenv("TETRA_STACK_CLEAR_MM"), 64); err == nil && v > 0 {
		return v
	}
	return 8.5
}()

const AltStackMM = 12.8           // (the old all-or-nothing limit on the helper's distance, kept for AltOK)
const OtherColumnU = 16.0 / 19.05 // own finger's other key at least this far sideways = another column

// SlideOK: key k's own finger presses key other a full column to the side, so an alt finger
// can take k without the two fingers crowding one column.
func (board Board) SlideOK(k, other KeyIndex) bool {
	dx := board[other].PhysicalCoord.X - board[k].PhysicalCoord.X
	if dx < 0 {
		dx = -dx
	}
	return dx >= float32(OtherColumnU)
}

// AltOK reports whether key k may be pressed by its i-th alt finger while its own finger
// presses key other with no crowding at all.
func (board Board) AltOK(k KeyIndex, i int, other KeyIndex) bool {
	if board[k].AltStack[i] == 0 {
		return true
	}
	return board.SlideOK(k, other)
}

// HelperPenalty: finger weight of the finger making an alt press (pinky 2.5, ring 1.3, middle
// and index 1, the weights WeightedSfb uses). A thumb reaching up to a bottom-row key keeps the
// key's own finger weight, as before.
func HelperPenalty(helper, own int) float64 {
	if helper == 4 || helper == 5 {
		return FingerPenalty(own)
	}
	return FingerPenalty(helper)
}

// Score-consistent costs for picking fingerings. Units: score points per unit of frequency
// divided by 12, so a same finger pair one key apart on the index costs 100 (usfbw first band
// -12). From the first bands of weights.toml:
const (
	costAltBigram  = 25.0     // alt press, bigram: rsfbw -6 x 0.5 x reach x helper weight x 100 / 12
	costAltSkip    = 10.0     // alt press, skipgram: rsfsw -2.4 x 0.5 x reach x helper weight x 100 / 12
	costLongBigram = 8.0 / 12 // stacking share of a same finger pair: ksfbw -8 vs usfbw -12
	costLongSkip   = 3.33 / 12
	costSfsShare   = 5.0 / 12 // same finger skip: usfsw -5
	costScissorB   = 2.0 / 12 // vsb -2 (T18: what it measures is now in RollPay)
	costScissorS   = 1.2 / 12 // vss -1.2 (T5: measured, 0.51 x vsb)
	costStretchB   = 2.6 / 12 // lsb -2.6 (T16)
	costStretchS   = 0.4 / 12 // lss -0.4
	costFullScB    = 500.0 / 12
	costFullScS    = 100.0 / 12
	costThumbSF    = 3000.0 / 12 // a same thumb pair: tsfbw -12 x 100 x the thumb's weight 2.5
	costRedirect   = 490.0 / 12  // redirectnothumbs -4.9 per % (T18: as measured)
	costRedirWeak  = 500.0 / 12  // redirectweak -5 per %
	// T14 (22 Dec): from the TypeGG typists (34 typist-layouts, 41M key presses). Same hand beats the other hand.
	costOneHand3 = 210.0 / 12  // inroll3nothumbs / outroll3nothumbs -2.1 per %: the third key of a one-hand roll
)

// T7 (21 Dec review): ONE price for a cover, used by the finger choice, the same finger pair stats
// (stats/tetra.go) and the covers outside same finger pairs (CoverCost). r = reach x helper weight / the
// key's own finger weight; 1.0 = a quarter of a same finger pair for the finger choice and escapes.
//
//	max  (T6): the larger of r and the floor. At floor 2 nothing ever exceeds it, so reach, stagger and
//	     the top/bottom-row discount no longer mattered.
//	add  (T7): a base price for any cover, plus the reach.
var CoverMode = func() string {
	if v := os.Getenv("TETRA_COVER_MODE"); v != "" {
		return v
	}
	return "add"
}()
var CoverBase = envFloat("TETRA_COVER_FLOOR", 1.0)

func envFloat(name string, def float64) float64 {
	if v, err := strconv.ParseFloat(os.Getenv(name), 64); err == nil {
		return v
	}
	return def
}

func CoverPrice(r float64) float64 {
	if CoverMode == "add" {
		return CoverBase + r
	}
	if r > CoverBase {
		return r
	}
	return CoverBase
}

// review switches (T7): 1 = the fix, 0 = the T6 behaviour
var fixChoice = envFloat("TETRA_FIX_CHOICE", 1) == 1
var fixDodge = envFloat("TETRA_FIX_DODGE", 1) == 1

const costInward = 0.0 // T8: no inward bonus (inpair 0)

// InwardPair: +1 a same-hand pair on two fingers that moves toward the index, -1 one that moves
// toward the pinky, 0 anything else (another hand, the same finger, a thumb).
func InwardPair(a, b BoardKey) float64 {
	if a.IsThumb() || b.IsThumb() || a.Finger == b.Finger || (a.Finger <= 4) != (b.Finger <= 4) {
		return 0
	}
	if (b.Finger > a.Finger) == (a.Finger <= 4) {
		return 1
	}
	return -1
}

func b2f(b bool) float64 {
	if b {
		return 1
	}
	return 0
}

// T14. IsHandPair: two keys typed by two fingers of one hand (a roll), no thumb. A same finger pair that another
// finger rescues is not one: those typists type it about as fast as a pair on two hands plus the price of a cover.
func (board Board) IsHandPair(bg Bigram) bool {
	a, b := board[bg[0]], board[bg[1]]
	return !a.IsThumb() && !b.IsThumb() && a.IsLeftHand() == b.IsLeftHand() && a.Finger != b.Finger && a.OwnFinger != b.OwnFinger
}

// T18. rollPay: what a pair on two fingers of one hand saves against two hands, in points per 1% of presses
// (1 point = 4% of a key press), for each finger pair and for keys 0, 1 or 2 rows apart. Measured on TypeGG's
// typists (34 typist-layouts, 41M key presses); the pairs seen least are pulled toward finger pair + row change.
var rollPay = [6][3]float64{
	{4.3, -1.4, -7.0}, // pinky+ring
	{4.3, 1.5, -2.4}, // pinky+middle
	{5.0, 4.2, 0.4}, // pinky+index
	{6.6, 2.1, -2.5}, // ring+middle
	{4.6, 2.7, 2.6}, // ring+index
	{6.5, 3.9, 2.1}, // middle+index
}

// RollPay is 0 for anything that is not such a pair.
func (board Board) RollPay(bg Bigram) float64 {
	if !board.IsHandPair(bg) {
		return 0
	}
	a, b := m(board[bg[0]].Finger), m(board[bg[1]].Finger)
	if a > b {
		a, b = b, a
	}
	d := board[bg[0]].BoardCoord.Row - board[bg[1]].BoardCoord.Row
	if d < 0 {
		d = -d
	}
	if d > 2 || a < 0 || b > 3 || a == b {
		return 0
	}
	i := int(a)*(7-int(a))/2 + int(b) - int(a) - 1
	return rollPay[i][d]
}

// IsHandRow: such a pair with its keys one row apart (two rows apart is a scissor, see ScissorRating)
func (board Board) IsHandRow(bg Bigram) bool {
	d := board[bg[0]].BoardCoord.Row - board[bg[1]].BoardCoord.Row
	return (d == 1 || d == -1) && board.IsHandPair(bg)
}

// IsOuterPair: such a pair on the pinky and the ring finger
func (board Board) IsOuterPair(bg Bigram) bool {
	return board.IsHandPair(bg) && m(board[bg[0]].Finger) < 2 && m(board[bg[1]].Finger) < 2
}

func (board Board) choices(k KeyIndex, altCost float64) ([]int, []float64) {
	key := board[k]
	f := []int{key.Finger}
	c := []float64{0}
	for i, af := range key.AltFingers {
		f = append(f, af)
		own := FingerPenalty(key.Finger)
		r := AltReach(key.AltDist[i]) * HelperPenalty(af, key.Finger) / own
		if fixChoice {
			r = CoverPrice(r)
		}
		c = append(c, altCost*r*own+ThumbBusyCost(key, af))
	}
	return f, c
}

// ThumbBusyCost: a thumb lent to a bottom-row key may be needed for its own keys (Space, Shift,
// Magic...) right before or after: that chance times a same thumb pair (cost units). 0 for fingers.
func ThumbBusyCost(key BoardKey, helper int) float64 {
	if helper != 4 && helper != 5 {
		return 0
	}
	return key.ThumbShare[helper-4] * costThumbSF
}

func (board Board) sameFingerUse(ks []KeyIndex, trigram bool) bool {
	same := func(a, b KeyIndex) bool { return a != b && board[a].Finger == board[b].Finger }
	if same(ks[0], ks[1]) {
		return true
	}
	if trigram {
		return same(ks[1], ks[2]) || same(ks[0], ks[2])
	}
	return false
}

// pair costs under the current fingering: a pair typed one after the other, or with a key between
func (board Board) bigramCost(a, b KeyIndex) float64 {
	bg := Bigram{a, b}
	cost := board.WeightedSfb(bg) + board.ScissorRating(bg)*costScissorB + board.StretchRating(bg)*costStretchB
	if board.IsFullScissor(bg) {
		cost += costFullScB
	}
	if fixChoice {
		cost += costInward * InwardPair(board[bg[0]], board[bg[1]])
	}
	cost -= board.RollPay(bg) * 100 / 12
	return cost
}

func (board Board) skipCost(a, b KeyIndex) float64 {
	bg := Bigram{a, b}
	cost := board.WeightedSfb(bg)*costSfsShare + board.ScissorRating(bg)*costScissorS + board.StretchRating(bg)*costStretchS
	if board.IsFullScissor(bg) {
		cost += costFullScS
	}
	return cost
}

// setBestFingering picks fingers for the distinct keys in ks, sets them on the
// board in place, and returns a function that puts the board back.
func (board Board) setBestFingering(ks []KeyIndex, trigram bool) func() {
	return board.setBestFingeringOpt(ks, trigram, true)
}

// Same finger skipgrams have a key in between, so the own finger has time to move: handing a
// key to a finger further away than AltStackMM is charged as stacking whatever the own finger does.
func (board Board) setBestFingeringSkip(ks []KeyIndex) func() {
	return board.setBestFingeringOpt(ks, false, false)
}

func (board Board) setBestFingeringOpt(ks []KeyIndex, trigram bool, stackCheck bool) func() {
	bigram := !trigram && stackCheck
	uniq := make([]KeyIndex, 0, 3)
	for _, k := range ks {
		dup := false
		for _, u := range uniq {
			if u == k {
				dup = true
			}
		}
		if !dup && len(board[k].AltFingers) > 0 {
			uniq = append(uniq, k)
		}
	}
	if len(uniq) == 0 {
		return func() {}
	}
	// Skipgrams and trigrams only switch a shared key to another finger to avoid using the same
	// finger twice; bigrams may also switch to avoid a stretch or scissor (paid for by xcov).
	if !bigram && !board.sameFingerUse(ks, trigram) {
		return func() {}
	}
	altCost, longShare := costAltBigram, costLongBigram
	if !stackCheck {
		altCost, longShare = costAltSkip, costLongSkip
	}
	orig := make([]int, len(uniq))
	for i, k := range uniq {
		orig[i] = board[k].Finger
	}
	opts := make([][]int, len(uniq))
	optc := make([][]float64, len(uniq))
	for i, k := range uniq {
		opts[i], optc[i] = board.choices(k, altCost)
	}
	best := math.Inf(1)
	bestPick := make([]int, len(uniq))
	pick := make([]int, len(uniq))
	var walk func(i int)
	walk = func(i int) {
		if i == len(uniq) {
			cost := 0.0
			for j, k := range uniq {
				board[k].Finger = opts[j][pick[j]]
			}
			for j, k := range uniq {
				c := optc[j][pick[j]] // cost of using a finger other than the key's own
				if pick[j] > 0 {
					// a same finger pair's two keys on the top and bottom rows: an easier rescue
					for _, o := range ks {
						if o != k && board[o].Finger == orig[j] && board[o].OwnFinger == orig[j] {
							if g := board.AltRowGap(k, o); g != 1 {
								// only the reach part gets easier, not the base price
								base := 0.0
								if fixChoice && CoverMode == "add" {
									base = altCost * CoverBase * FingerPenalty(orig[j])
								}
								c = base + (c-base)*g
							}
							break
						}
					}
				}
				cost += c
			}
			// finger stacking: a long alt press crowds the key's own finger when that finger stays
			// in the key's column (or, for a skipgram, whenever it is longer than AltStackMM)
			for j, k := range uniq {
				if pick[j] == 0 {
					continue
				}
				t := board[k].AltStack[pick[j]-1]
				if t == 0 {
					continue
				}
				own := orig[j]
				share := t * longShare * 100 * FingerPenalty(own)
				if !stackCheck {
					cost += share
					continue
				}
				for _, o := range ks {
					if o == k || board[o].Finger != own {
						continue
					}
					if !board.SlideOK(k, o) {
						cost += share
						break
					}
				}
			}
			if trigram {
				t := Trigram{ks[0], ks[1], ks[2]}
				cost += board.bigramCost(ks[0], ks[1]) + board.bigramCost(ks[1], ks[2]) + board.skipCost(ks[0], ks[2])
				if board.IsRedirect(t) {
					cost += costRedirect
					if board.IsRedirectWeak(t) {
						cost += costRedirWeak
					}
				}
				if (board.IsInroll3(t) || board.IsOutroll3(t)) && !board[t[0]].IsThumb() && !board[t[1]].IsThumb() && !board[t[2]].IsThumb() {
					cost += costOneHand3
				}
			} else if stackCheck {
				cost += board.bigramCost(ks[0], ks[1])
			} else {
				cost += board.skipCost(ks[0], ks[1])
			}
			if cost < best-1e-9 {
				best = cost
				copy(bestPick, pick)
			}
			return
		}
		for p := range opts[i] {
			pick[i] = p
			walk(i + 1)
		}
	}
	walk(0)
	for j, k := range uniq {
		board[k].Finger = opts[j][bestPick[j]]
	}
	return func() {
		for j, k := range uniq {
			board[k].Finger = orig[j]
		}
	}
}

// CoverCost: the xcov stat for a bigram under the chosen fingering: alt presses that are not
// escaping a same finger pair (those are charged by rsfbw / ksfbw), at the rsfbw rate:
// 0.5 x reach x 100 x the helper finger's weight, per alt press, plus for a thumb the chance that
// it is needed for its own keys next to the covered key.
func (board Board) CoverCost(bg Bigram) float64 {
	a, b := board[bg[0]], board[bg[1]]
	if bg[0] != bg[1] && a.OwnFinger == b.OwnFinger && !a.PhysicalCoord.Equals(b.PhysicalCoord) &&
		!(a.OwnFinger == 4 || a.OwnFinger == 5) {
		return 0
	}
	cost := 0.0
	for i, k := range bg {
		if i == 1 && bg[1] == bg[0] {
			break
		}
		key := board[k]
		if key.Finger == key.OwnFinger {
			continue
		}
		for j, af := range key.AltFingers {
			if af == key.Finger {
				own := FingerPenalty(key.OwnFinger)
				r := AltReach(key.AltDist[j]) * HelperPenalty(af, key.OwnFinger) / own
				if fixDodge {
					r = CoverPrice(r)
				}
				cost += 0.5 * r * own * 100
				// a thumb's chance of being needed for its own keys, charged as a same thumb pair
				// (tsfbw -12) in xcov's units (-6)
				cost += ThumbBusyCost(key, af) * 12 / 6
				break
			}
		}
	}
	return cost
}

// BestFingering: the fingers the scorer uses for these keys (bigram, or trigram), for checks.
func (board Board) BestFingering(ks []KeyIndex, trigram bool) []int {
	restore := board.setBestFingering(ks, trigram)
	out := make([]int, len(ks))
	for i, k := range ks {
		out[i] = board[k].Finger
	}
	restore()
	return out
}
