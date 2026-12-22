package core

// Tetra: shared-key fingering.
//
// A key with HasAlt can be pressed by its own finger or by AltFinger. For every
// bigram, skipgram and trigram the scorer picks the fingering a typist would
// use: avoid same-finger presses first, then scissors, stretches and
// redirects, prefer inward rolls, and use the second finger only when it helps.
// All finger-based stats are then computed with that fingering. The shared-key
// stats themselves (usfb/asfb and friends) keep looking at the board as defined.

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

// Finger stacking: an alt press reaching further than AltStackMM (a key not staggered at
// least 1/4 key toward the helper finger) is only possible when the key's own finger is busy
// in another column at that moment (the index on its extra column), so the helper slides
// into the column the own finger left. If the own finger stays in the key's column, the two
// fingers would stack in one column, so that alt press is not allowed. The own finger's other
// key has to be a full column away (16 mm on 17 mm columns): with less, the two fingers crowd
// one column (e.g. s then k with k only 12.75 mm to the side).
const AltStackMM = 12.8
const OtherColumnU = 16.0 / 19.05 // own finger's other key at least this far sideways = another column
const StackCost = 50.0            // extra fingering cost of a stacking / column-away alt press (a same finger press costs 100)

// AltOK reports whether key k may be pressed by its i-th alt finger while its own finger
// presses key other.
func (board Board) AltOK(k KeyIndex, i int, other KeyIndex) bool {
	key := board[k]
	if key.AltDist[i] <= AltStackMM {
		return true
	}
	dx := board[other].PhysicalCoord.X - key.PhysicalCoord.X
	if dx < 0 {
		dx = -dx
	}
	return dx >= float32(OtherColumnU)
}

// cost of using an alt finger when picking fingerings (a same finger press costs 100)
func altUseCost(dist float32) float64 { return 1 + 19*AltReach(dist) }

func (board Board) choices(k KeyIndex) ([]int, []float64) {
	key := board[k]
	f := []int{key.Finger}
	c := []float64{0}
	for i, af := range key.AltFingers {
		f = append(f, af)
		c = append(c, altUseCost(key.AltDist[i]))
	}
	return f, c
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

func (board Board) bigramCost(a, b KeyIndex) float64 {
	cost := 0.0
	if a != b && board[a].Finger == board[b].Finger {
		cost += 100
	}
	cost += board.ScissorRating(Bigram{a, b})/20 + board.StretchRating(Bigram{a, b})/80
	return cost
}

// setBestFingering picks fingers for the distinct keys in ks, sets them on the
// board in place, and returns a function that puts the board back.
func (board Board) setBestFingering(ks []KeyIndex, trigram bool) func() {
	return board.setBestFingeringOpt(ks, trigram, true)
}

// Same finger skipgrams have a key in between, so the own finger has time to move: a typist
// only hands a key to the neighbouring finger when it sits within reach (staggered at least
// 1/4 key toward it, AltDist <= AltStackMM); no long reach-overs for skipgrams.
func (board Board) setBestFingeringSkip(ks []KeyIndex) func() {
	return board.setBestFingeringOpt(ks, false, false)
}

func (board Board) setBestFingeringOpt(ks []KeyIndex, trigram bool, stackCheck bool) func() {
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
	// A typist only switches a shared key to its other finger to avoid using the same
	// finger twice (in a row, or around one key in a trigram). With no same-finger
	// use under the normal fingering, every key keeps its own finger.
	if !board.sameFingerUse(ks, trigram) {
		return func() {}
	}
	orig := make([]int, len(uniq))
	for i, k := range uniq {
		orig[i] = board[k].Finger
	}
	opts := make([][]int, len(uniq))
	optc := make([][]float64, len(uniq))
	for i, k := range uniq {
		opts[i], optc[i] = board.choices(k)
	}
	best := -1.0
	bestPick := make([]int, len(uniq))
	pick := make([]int, len(uniq))
	var walk func(i int)
	walk = func(i int) {
		if i == len(uniq) {
			cost := 0.0
			for j, k := range uniq {
				board[k].Finger = opts[j][pick[j]]
				cost += optc[j][pick[j]] // cost of using a finger other than the key's own
			}
			// finger stacking: a long alt press is comfortable only when the key's own finger is in
			// another column; otherwise (two fingers in one column, or a skipgram handed to a finger
			// a column away) it is possible but awkward, so it costs most of a same finger press
			for j, k := range uniq {
				if pick[j] == 0 || board[k].AltDist[pick[j]-1] <= AltStackMM {
					continue
				}
				if !stackCheck {
					cost += StackCost
					continue
				}
				own := orig[j]
				for _, m := range ks {
					if m == k || board[m].Finger != own {
						continue
					}
					dx := board[m].PhysicalCoord.X - board[k].PhysicalCoord.X
					if dx < 0 {
						dx = -dx
					}
					if dx < float32(OtherColumnU) {
						cost += StackCost
						break
					}
				}
			}
			if trigram {
				t := Trigram{ks[0], ks[1], ks[2]}
				cost += board.bigramCost(ks[0], ks[1]) + board.bigramCost(ks[1], ks[2])
				if ks[0] != ks[2] && board[ks[0]].Finger == board[ks[2]].Finger {
					cost += 10
				}
				if board.IsRedirect(t) {
					cost += 3
				}
				if board.IsInroll2(t) || board.IsInroll3(t) {
					cost -= 1
				}
			} else {
				cost += board.bigramCost(ks[0], ks[1])
			}
			if best < 0 || cost < best-1e-9 {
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
