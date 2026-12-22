package core

import (
	"math"
	"os"
)

// ngrams

type Monogram [1]KeyIndex
type Bigram [2]KeyIndex // will also be used for the skipgram
type Trigram [3]KeyIndex

type AnyNgram interface {
	Monogram | Bigram | Trigram
}

func (m Monogram) GetString(keys []rune) string {
	return string(keys[m[0]])
}

func (b Bigram) GetString(keys []rune) string {
	return string(keys[b[0]]) + string(keys[b[1]])
}

func (t Trigram) GetString(keys []rune) string {
	return string(keys[t[0]]) + string(keys[t[1]]) + string(keys[t[2]])
}

// Maps from an n-gram to its possible stats

type MonogramToStats map[[1]rune]MonogramStats
type BigramToStats map[[2]rune]BigramStats
type SkipgramToStats map[[2]rune]SkipgramStats
type TrigramToStats map[[3]rune]TrigramStats

// Monogram rules

func (board Board) HoldUsage(m Monogram, usage *[10]float64, amount float64, isHold bool) {
	if isHold {
		usage[board[m[0]].Finger] += amount
	}
}

func (board Board) LayerUsage(m Monogram, usage *[10]float64, amount float64, isLayer bool) {
	if isLayer {
		usage[board[m[0]].Finger] += amount
	}
}

// Bigram/Skipgram rules

// Mirror function.
func m(finger int) int {
	if finger >= 5 {
		return 9 - finger
	}
	return finger
}

func (board Board) IsSfb(bg Bigram) bool {
	b0 := board[bg[0]]
	b1 := board[bg[1]]
	return !b0.PhysicalCoord.Equals(b1.PhysicalCoord) && b0.Finger == b1.Finger
}

// Sfb has a 2.5 multiplier if on pinkies or thumbs, and a 1.3 multiplier on rings
// It is then multiplied by the distance, however, a distance of 1.15u or less is
// treated as 1u
func (board Board) WeightedSfb(ngram Bigram) float64 {
	b0 := board[ngram[0]]
	b1 := board[ngram[1]]
	if b0.PhysicalCoord.Equals(b1.PhysicalCoord) || b0.Finger != b1.Finger {
		return 0
	}

	fingerPenalty := 1.0
	if m(b0.Finger) == 0 || m(b0.Finger) == 4 {
		fingerPenalty = 2.5
	} else if m(b0.Finger) == 1 {
		fingerPenalty = 1.3
	}

	distancePenalty := b0.GetKeyDistance(b1) - 0.15
	if distancePenalty <= 1 {
		distancePenalty = 1.0
	}

	return 100 * distancePenalty * fingerPenalty
}

// FingerPenalty: mana2's finger weights (pinky and thumb 2.5, ring 1.3, middle and index 1),
// the same ones WeightedSfb uses.
func FingerPenalty(f int) float64 {
	switch m(f) {
	case 0, 4:
		return 2.5
	case 1:
		return 1.3
	}
	return 1.0
}

// fingerLength: pinky < ring = index < middle (thumbs 0)
func fingerLength(f int) int {
	switch m(f) {
	case 0:
		return 1
	case 1, 3:
		return 2
	case 2:
		return 3
	}
	return 0
}

// IsFullScissor (AKL definition): neighbouring fingers on one hand, one key on the top row and
// one on the bottom row, the SHORTER finger on the top row and the longer one curled down.
func (board Board) IsFullScissor(bg Bigram) bool {
	a := board[bg[0]]
	b := board[bg[1]]
	if a.IsThumb() || b.IsThumb() || a.IsLeftHand() != b.IsLeftHand() {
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

func (board Board) IsSkb(bg Bigram) bool {
	b0 := board[bg[0]]
	b1 := board[bg[1]]
	return b0.PhysicalCoord.Equals(b1.PhysicalCoord) && b0.Finger == b1.Finger
}

func (board Board) StretchRating(bg Bigram) float64 {
	b0 := board[bg[0]]
	b1 := board[bg[1]]
	// Tetra: two keys each pressed by its own finger in that finger's home column are never a
	// stretch, whatever the row stagger; stretches come from leaving the column (the index on
	// its inner column, a finger covering for a neighbour)
	if b0.OwnCol && b1.OwnCol && b0.Finger == b0.OwnFinger && b1.Finger == b1.OwnFinger {
		return 0
	}
	if b0.IsLeftHand() == b1.IsLeftHand() && !b0.IsThumb() && !b1.IsThumb() && b0.Finger != b1.Finger {
		// splay: measured from where each fingertip naturally lands at its row, so a spread the
		// fingers make by themselves as they extend or curl is not counted as a stretch
		dx := math.Abs(float64(b0.EffX(b0.Finger)) - float64(b1.EffX(b1.Finger)))
		fx := math.Abs(float64(b0.Finger) - float64(b1.Finger))

		return 80 * math.Max(math.Pow(math.Max(dx-0.25, 0)/fx, 2)-1, 0)
	} else {
		return 0
	}
}

var scissorPenaltyMap = [4][4][2]float64{}

// Scissor weights per finger pair (outer = nearer the index, inner), as
// {outer finger lower, outer finger higher}.
//
// mana2's rule-of-thumb weights (TETRA_SCISSOR=mana) are kept for their direction (which
// finger up is the bad way round), but by default each pair is rescaled by how strongly
// the two fingers drag each other along, measured as finger individuation (Hager-Ross &
// Schieber 2000, J Neurosci 20:8542, self-paced, right and left hands averaged:
// index 0.978, middle 0.936, ring 0.9025, little 0.944). Pair weight ~ (1-II_a) + (1-II_b),
// scaled so the average over the six pairs is unchanged. Index pairs get lighter (the index
// has its own extensor), ring pairs heavier (the ring is the most tied to its neighbours).
var scissorPenaltyMana = [4][4][2]float64{}

func init() {
	scissorPenaltyMana[3][2] = [2]float64{0, 1.5}     // index-middle
	scissorPenaltyMana[3][1] = [2]float64{0, 1}       // index-ring
	scissorPenaltyMana[3][0] = [2]float64{0, 1.0}     // index-pinky
	scissorPenaltyMana[2][1] = [2]float64{0.5, 1}     // middle-ring
	scissorPenaltyMana[2][0] = [2]float64{1.75, 0.75} // middle-pinky
	scissorPenaltyMana[1][0] = [2]float64{2.25, 0.5}  // ring-pinky
	scissorPenaltyMap = scissorPenaltyMana
	if os.Getenv("TETRA_SCISSOR") == "mana" {
		return
	}
	ii := [4]float64{0.944, 0.9025, 0.936, 0.978} // little, ring, middle, index
	pairs := [][2]int{{3, 2}, {3, 1}, {3, 0}, {2, 1}, {2, 0}, {1, 0}}
	coup := map[[2]int]float64{}
	mean := 0.0
	for _, p := range pairs {
		coup[p] = (1 - ii[p[0]]) + (1 - ii[p[1]])
		mean += coup[p] / float64(len(pairs))
	}
	for _, p := range pairs {
		s := coup[p] / mean
		scissorPenaltyMap[p[0]][p[1]] = [2]float64{scissorPenaltyMana[p[0]][p[1]][0] * s, scissorPenaltyMana[p[0]][p[1]][1] * s}
	}
}

// ScissorWeights returns the pair weights in use (for checks and reports).
func ScissorWeights() [4][4][2]float64 { return scissorPenaltyMap }

func (board Board) ScissorRating(bg Bigram) float64 {
	b0 := board[bg[0]]
	b1 := board[bg[1]]
	// Early exit
	if b0.IsThumb() ||
		b1.IsThumb() ||
		b0.IsLeftHand() != b1.IsLeftHand() ||
		b0.Finger == b1.Finger ||
		b0.ScissorY == b1.ScissorY {
		return 0
	}

	f1 := m(b0.Finger)
	f2 := m(b1.Finger)

	type pair struct {
		outer int
		inner int
	}

	// Normalize so outer > inner
	var outer, inner int
	var outerY, innerY float32

	if f1 > f2 {
		outer = f1
		inner = f2
		outerY = b0.ScissorY
		innerY = b1.ScissorY
	} else {
		outer = f2
		inner = f1
		outerY = b1.ScissorY
		innerY = b0.ScissorY
	}

	penalties := scissorPenaltyMap[outer][inner]

	// Y increases downward -> larger Y = physically lower
	index := 1
	if outerY > innerY {
		index = 0
	}

	verticalDistance := math.Pow(
		math.Max(
			math.Abs(float64(outerY-innerY))-0.25,
			0,
		),

		2.5,
	)

	scissorRollPenalty := 2.0

	isInroll := f1 < f2
	isOutroll := f1 > f2

	rollFactor := 1.0
	switch {
	case index == 0 && isInroll:
		rollFactor = scissorRollPenalty
	case index == 1 && isOutroll:
		rollFactor = scissorRollPenalty
	}

	return penalties[index] * verticalDistance * rollFactor * 84.2
}

// Trigram rules

func (board Board) IsRedirect(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return t[0].IsLeftHand() == t[1].IsLeftHand() && t[1].IsLeftHand() == t[2].IsLeftHand() &&
		t[0].Finger != t[1].Finger && t[1].Finger != t[2].Finger &&
		t[0].Finger < t[1].Finger != (t[1].Finger < t[2].Finger)
}

func (board Board) IsRedirectThumbless(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) && !(t[0].IsThumb() || t[1].IsThumb() || t[2].IsThumb())
}

func (board Board) IsRedirectIndexless(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) && !(m(t[0].Finger) == 3 || m(t[1].Finger) == 3 || m(t[2].Finger) == 3)
}

func (board Board) IsRedirectPinky(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) && (m(t[0].Finger) == 0 || m(t[1].Finger) == 0 || m(t[2].Finger) == 0)
}

func (board Board) IsRedirectSfs(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) && t[0].Finger == t[2].Finger
}

func (board Board) IsRedirectPinkySfs(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) && t[0].Finger == t[2].Finger && (m(t[0].Finger) == 0 || m(t[1].Finger) == 0 || m(t[2].Finger) == 0)
}

func (board Board) IsRedirectWeak(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsRedirect(tg) &&
		t[0].Finger != 3 && t[1].Finger != 3 && t[2].Finger != 3 &&
		t[0].Finger != 6 && t[1].Finger != 6 && t[2].Finger != 6 &&
		!t[0].IsThumb() && !t[1].IsThumb() && !t[2].IsThumb()
}

func (board Board) IsRedirectSfsWeak(tg Trigram) bool {
	return board.IsRedirectSfs(tg) && board.IsRedirectWeak(tg)
}

func (board Board) IsAlternation(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return t[0].IsLeftHand() != t[1].IsLeftHand() && t[1].IsLeftHand() != t[2].IsLeftHand()
}

func (board Board) IsAlternationSfs(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.IsAlternation(tg) && t[0].Finger == t[2].Finger
}

// Helper function.
func (board Board) isRoll2(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return t[0].IsLeftHand() != t[2].IsLeftHand() &&
		t[0].Finger != t[1].Finger && t[1].Finger != t[2].Finger
}

func (board Board) IsInroll2(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.isRoll2(tg) &&
		((t[0].IsLeftHand() == t[1].IsLeftHand() && t[0].Finger > t[1].Finger) ||
			(t[0].IsLeftHand() != t[1].IsLeftHand() && t[2].Finger < t[1].Finger)) != t[1].IsLeftHand()
}

func (board Board) IsOutroll2(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return board.isRoll2(tg) &&
		((t[0].IsLeftHand() == t[1].IsLeftHand() && t[0].Finger > t[1].Finger) ||
			(t[0].IsLeftHand() != t[1].IsLeftHand() && t[2].Finger < t[1].Finger)) == t[1].IsLeftHand()
}

func (board Board) IsInroll3(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return t[0].IsLeftHand() == t[1].IsLeftHand() && t[1].IsLeftHand() == t[2].IsLeftHand() &&
		t[0].Finger != t[1].Finger && t[1].Finger != t[2].Finger && t[0].Finger != t[2].Finger &&
		m(t[0].Finger) < m(t[1].Finger) && m(t[1].Finger) < m(t[2].Finger)
}

func (board Board) IsOutroll3(tg Trigram) bool {
	t := []BoardKey{board[tg[0]], board[tg[1]], board[tg[2]]}
	return t[0].IsLeftHand() == t[1].IsLeftHand() && t[1].IsLeftHand() == t[2].IsLeftHand() &&
		t[0].Finger != t[1].Finger && t[1].Finger != t[2].Finger && t[0].Finger != t[2].Finger &&
		m(t[0].Finger) > m(t[1].Finger) && m(t[1].Finger) > m(t[2].Finger)
}

func (b Board) IsGoodRoll(t Trigram) bool {
	return (b.IsInroll2(t) || b.IsInroll3(t) || b.IsOutroll2(t) || b.IsOutroll3(t)) &&
		(b.ScissorRating(Bigram{t[0], t[1]}) == 0 &&
			b.ScissorRating(Bigram{t[1], t[2]}) == 0)
}

// Possible stats

type StatValueType interface {
	float64 | [10]float64
}

type StatDefn[U AnyNgram] struct {
	Id string

	GetStat func(board *Board, ngram U) float64

	ViewingName  string
	Visible      bool
	IsPercentage bool
	IsSubStat    bool
	IsThumbStat  bool
}

var fingerSuffixNames = [10]string{
	"-LP",
	"-LR",
	"-LM",
	"-LI",
	"-LT",
	"-RT",
	"-RI",
	"-RM",
	"-RR",
	"-RP",
}

func (defn StatDefn[Monogram]) GetForAllFingers() []StatDefn[Monogram] {
	stats := []StatDefn[Monogram]{}

	for i := range 10 {
		modifiedStat := defn
		modifiedStat.Id = defn.Id + fingerSuffixNames[i]
		modifiedStat.GetStat = func(board *Board, ngram Monogram) float64 {
			m := (*board)[ngram[0]]
			return boolToF(m.Finger == i) * defn.GetStat(board, ngram)
		}
		stats = append(stats, modifiedStat)
	}

	return stats
}

type Stat struct {
	Id    string
	Value float64
}

type MonogramStatsDefns []StatDefn[Monogram]
type MonogramStats []Stat

// Finds a monogram stat by id. Returns a stat and whether it was found.
func (m MonogramStats) GetStatById(id string) (Stat, bool) {
	for i := range m {
		if m[i].Id == id {
			return m[i], true
		}
	}
	return Stat{}, false
}

// Finds a list related monogram stats that all have the same prefix, but with the different finger suffixes.
func (m MonogramStats) GetRelatedStatsById(id string) ([10]Stat, bool) {
	stats := [10]Stat{}
	for fingerIndex, fingerName := range fingerSuffixNames {
		stat, found := m.GetStatById(id + fingerName)
		if !found {
			return [10]Stat{}, false
		}
		stats[fingerIndex] = stat
	}
	return stats, true
}

type BigramStatsDefns []StatDefn[Bigram]
type BigramStats []Stat

// Finds a bigram stat by id. Returns a stat and whether it was found.
func (b BigramStats) GetStatById(id string) (Stat, bool) {
	for i := range b {
		if b[i].Id == id {
			return b[i], true
		}
	}
	return Stat{}, false
}

type SkipgramStatsDefns []StatDefn[Bigram]
type SkipgramStats []Stat

// Finds a skipgram stat by id. Returns a stat and whether it was found.
func (s SkipgramStats) GetStatById(id string) (Stat, bool) {
	for i := range s {
		if s[i].Id == id {
			return s[i], true
		}
	}
	return Stat{}, false
}

type TrigramStatsDefns []StatDefn[Trigram]
type TrigramStats []Stat

// Finds a trigram stat by id. Returns a stat and whether it was found.
func (t TrigramStats) GetStatById(id string) (Stat, bool) {
	for i := range t {
		if t[i].Id == id {
			return t[i], true
		}
	}
	return Stat{}, false
}

type StatsDefnsType struct {
	MonogramStats MonogramStatsDefns `json:"monogramStats"`
	BigramStats   BigramStatsDefns   `json:"bigramStats"`
	SkipgramStats SkipgramStatsDefns `json:"skipgramStats"`
	TrigramStats  TrigramStatsDefns  `json:"trigramStats"`
}

type Stats struct {
	MonogramStats MonogramStats `json:"monogramStats"`
	BigramStats   BigramStats   `json:"bigramStats"`
	SkipgramStats SkipgramStats `json:"skipgramStats"`
	TrigramStats  TrigramStats  `json:"trigramStats"`
}

var StatsDefns = StatsDefnsType{}

func boolToF(b bool) float64 {
	if b {
		return 1
	} else {
		return 0
	}
}

// Stat functions that engines will call for each ngram. Applies each stat to each ngram

// An Engine calls this to mutate and update the provided monogram stats.
func (board Board) UpdateMonogramStats(m Monogram, stats *MonogramStats, freq float64, isHold, isLayer bool) {
	// Missing hold and layer usage!
	if len(*stats) != len(StatsDefns.MonogramStats) {
		*stats = make(MonogramStats, len(StatsDefns.MonogramStats))
	}
	for i, stat := range StatsDefns.MonogramStats {
		(*stats)[i].Id = stat.Id
		(*stats)[i].Value += stat.GetStat(&board, m) * float64(freq)
	}
}

// An Engine calls this to mutate and update the provided bigram stats.
func (board Board) UpdateBigramStats(b Bigram, stats *BigramStats, freq float64) {
	if len(*stats) != len(StatsDefns.BigramStats) {
		*stats = make(BigramStats, len(StatsDefns.BigramStats))
	}
	for i, stat := range StatsDefns.BigramStats {
		if keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, b) * float64(freq)
		}
	}
	restore := board.setBestFingering([]KeyIndex{b[0], b[1]}, false)
	for i, stat := range StatsDefns.BigramStats {
		if !keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, b) * float64(freq)
		}
	}
	restore()
}

// An Engine calls this to mutate and update the provided skipgram stats.
func (board Board) UpdateSkipgramStats(s Bigram, stats *SkipgramStats, freq float64) {
	if len(*stats) != len(StatsDefns.SkipgramStats) {
		*stats = make(SkipgramStats, len(StatsDefns.SkipgramStats))
	}
	for i, stat := range StatsDefns.SkipgramStats {
		if keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, s) * float64(freq)
		}
	}
	restore := board.setBestFingeringSkip([]KeyIndex{s[0], s[1]})
	for i, stat := range StatsDefns.SkipgramStats {
		if !keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, s) * float64(freq)
		}
	}
	restore()
}

// An Engine calls this to mutate and update the provided trigram stats.
func (board Board) UpdateTrigramStats(t Trigram, stats *TrigramStats, freq float64) {
	if len(*stats) != len(StatsDefns.TrigramStats) {
		*stats = make(TrigramStats, len(StatsDefns.TrigramStats))
	}
	for i, stat := range StatsDefns.TrigramStats {
		if keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, t) * float64(freq)
		}
	}
	restore := board.setBestFingering([]KeyIndex{t[0], t[1], t[2]}, true)
	for i, stat := range StatsDefns.TrigramStats {
		if !keepOriginalFingering[stat.Id] {
			(*stats)[i].Id = stat.Id
			(*stats)[i].Value += stat.GetStat(&board, t) * float64(freq)
		}
	}
	restore()
}

// Stat functions that the endpoint (eg: ui) will call

// Initialises a Stats struct with all the correct stat ids, and zero values.
func InitStats() Stats {
	stats := Stats{}
	stats.MonogramStats = make(MonogramStats, 0, len(StatsDefns.MonogramStats))
	for _, statDefn := range StatsDefns.MonogramStats {
		stats.MonogramStats = append(stats.MonogramStats, Stat{Id: statDefn.Id, Value: 0.})
	}
	stats.BigramStats = make(BigramStats, 0, len(StatsDefns.BigramStats))
	for _, statDefn := range StatsDefns.BigramStats {
		stats.BigramStats = append(stats.BigramStats, Stat{Id: statDefn.Id, Value: 0.})
	}
	stats.SkipgramStats = make(SkipgramStats, 0, len(StatsDefns.SkipgramStats))
	for _, statDefn := range StatsDefns.SkipgramStats {
		stats.SkipgramStats = append(stats.SkipgramStats, Stat{Id: statDefn.Id, Value: 0.})
	}
	stats.TrigramStats = make(TrigramStats, 0, len(StatsDefns.TrigramStats))
	for _, statDefn := range StatsDefns.TrigramStats {
		stats.TrigramStats = append(stats.TrigramStats, Stat{Id: statDefn.Id, Value: 0.})
	}
	return stats
}

func InitBigramStats() BigramStats {
	bigramStats := make(BigramStats, len(StatsDefns.BigramStats))
	for i, statDefn := range StatsDefns.BigramStats {
		bigramStats[i] = Stat{Id: statDefn.Id, Value: 0.}
	}
	return bigramStats
}

func InitSkipgramStats() SkipgramStats {
	skipgramStats := make(SkipgramStats, len(StatsDefns.SkipgramStats))
	for i, statDefn := range StatsDefns.SkipgramStats {
		skipgramStats[i] = Stat{Id: statDefn.Id, Value: 0.}
	}
	return skipgramStats
}

func InitTrigramStats() TrigramStats {
	trigramStats := make(TrigramStats, len(StatsDefns.TrigramStats))
	for i, statDefn := range StatsDefns.TrigramStats {
		trigramStats[i] = Stat{Id: statDefn.Id, Value: 0.}
	}
	return trigramStats
}

// Collects all stats from an engine, and turns them into a percentage. Endpoints such as a ui will call this.
func GetStats(layout Layout, engine Engine, loadedCorpus any) Stats {
	stats := InitStats()

	monograms, count := engine.GetAllMonogramStats(layout, loadedCorpus)
	for _, freq := range monograms {
		for i := range StatsDefns.MonogramStats {
			stats.MonogramStats[i].Value = stats.MonogramStats[i].Value + freq[i].Value/float64(count)
		}
	}

	bigrams, count := engine.GetAllBigramStats(layout, loadedCorpus)
	for _, freq := range bigrams {
		for i := range StatsDefns.BigramStats {
			stats.BigramStats[i].Value = stats.BigramStats[i].Value + freq[i].Value/float64(count)
		}
	}

	skipgrams, count := engine.GetAllSkipgramStats(layout, loadedCorpus)
	for _, freq := range skipgrams {
		for i := range StatsDefns.SkipgramStats {
			stats.SkipgramStats[i].Value = stats.SkipgramStats[i].Value + freq[i].Value/float64(count)
		}
	}

	trigrams, count := engine.GetAllTrigramStats(layout, loadedCorpus)
	for _, freq := range trigrams {
		for i := range StatsDefns.TrigramStats {
			stats.TrigramStats[i].Value = stats.TrigramStats[i].Value + freq[i].Value/float64(count)
		}
	}

	return stats
}
