package core

import (
	"math"
)

// type representing a character that a key can output, will likely be changed to int in the future

const EmptyChar rune = 0

type PhysicalCoordinate struct {
	X float32
	Y float32
}

type BoardCoordinate struct {
	Column int
	Row    int
}

type BoardKey struct {
	Layer         string
	PhysicalCoord PhysicalCoordinate
	BoardCoord    BoardCoordinate
	Finger        int
	IsHold        bool
	// Tetra: a second finger that may press this key (alt fingering).
	HasAlt    bool
	AltFinger int
	// Tetra: every finger that may press this key besides its own, nearest first, with
	// the sideways distance (mm) from that finger's home column. HasAlt/AltFinger mirror
	// the nearest one. The cost of using an alt finger grows with its distance.
	AltFingers []int
	AltDist    []float32
	// Tetra: for each alt finger, how much its press crowds the key's own finger (0..1): 0 when
	// the key is staggered at least 1/4 key (StackClearMM) toward that finger, 1 when it sits in
	// its own column (or leans away), linear between. Set from the board geometry at load time;
	// splay changes how far the helper reaches (AltDist), not where the key sits.
	AltStack []float64
	// Tetra: how often each thumb (left, right) is busy with its own keys (share of all key
	// presses). Lending a thumb to a bottom-row key risks it being needed right before or after.
	ThumbShare [2]float64
	// Tetra: vertical position used by the scissor stat. Equals the physical y,
	// unless the layout sets scissorRowPitch, in which case it is row * pitch
	// (finger space: a column stagger that matches finger length is not a scissor).
	ScissorY float32
	// Tetra: a thumb key's resting position (the middle key of its thumb row), for thumb reach
	ThumbHome    PhysicalCoordinate
	HasThumbHome bool
	// Tetra: the finger the key was loaded with (Finger is switched to an alt finger while
	// fingerings are tried) and whether the key sits in that finger's home column
	OwnFinger int
	OwnCol    bool
	// Tetra splay: where each finger's tip naturally sits sideways at this key's row, relative
	// to its home column (u; 0 on the home row and when the layout gives no fingerDriftMM).
	// Fingers converge as they curl and fan out as they extend, so a finger reaching up or down
	// a row drifts sideways by itself. Indexed by finger (0-9).
	DriftRow [10]float32
}

// EffX: the key's sideways position as seen by finger f, measured from where f's tip
// naturally lands at this key's row (the splay drift taken out).
func (key BoardKey) EffX(f int) float32 {
	if f < 0 || f > 9 {
		return key.PhysicalCoord.X
	}
	return key.PhysicalCoord.X - key.DriftRow[f]
}

type Board []BoardKey
type KeyIndex int

// Returns true if the key is found on the left hand, i.e. the first five fingers. Includes thumbs.
func (key BoardKey) IsLeftHand() bool {
	return 0 <= key.Finger && key.Finger <= 4
}

func (key BoardKey) IsThumb() bool {
	return key.Finger == 4 || key.Finger == 5
}

// Returns true if a pair of physical coordinates matches another pair.
func (coordinate1 PhysicalCoordinate) Equals(coordinate2 PhysicalCoordinate) bool {
	return coordinate1.X == coordinate2.X && coordinate1.Y == coordinate2.Y
}

// Returns the Pythagorean distance between two keys.
func (key1 BoardKey) GetKeyDistance(key2 BoardKey) float64 {
	return math.Sqrt(
		math.Pow(float64(key2.PhysicalCoord.X-key1.PhysicalCoord.X), 2) +
			math.Pow(float64(key2.PhysicalCoord.Y-key1.PhysicalCoord.Y), 2),
	)
}

type Combo []KeyIndex

// Returns true if a combo perfectly matches another combo, both in length and in values.
func (combo1 Combo) Equals(combo2 Combo) bool {
	if len(combo1) != len(combo2) {
		return false
	}

	for coordinateIndex := range combo1 {
		if combo1[coordinateIndex] != combo2[coordinateIndex] {
			return false
		}
	}

	return true
}

// Returns the number of rows in a layout, including the thumbs.
func (board Board) GetRowsLength() int {
	keyForEachRow := make(map[int]struct{})

	for _, key := range board {
		keyForEachRow[key.BoardCoord.Row] = struct{}{}
	}

	return len(keyForEachRow)
}

// Returns the number of columns in a layout, for each unique X coordinate.
func (board Board) GetColumnsLength() int {
	keyForEachColumn := make(map[int]struct{})

	for _, key := range board {
		keyForEachColumn[key.BoardCoord.Column] = struct{}{}
	}

	return len(keyForEachColumn)
}

// Returns a slice of boardKeys in a layout who's Y value matches what is provided.
func (b Board) GetRow(rowNumber int) []BoardKey {
	row := []BoardKey{}

	for _, key := range b {
		if key.BoardCoord.Row == rowNumber {
			row = append(row, key)
		}
	}

	return row
}

type layoutMagicRule struct {
	From  string
	To    string
	Layer string
}

// Finds a single matching magic rule based on an input of combos, if not found, a false value will be returned.
func (l Layout) MatchMagicInput(input string) (layoutMagicRule, bool) {
	for _, rule := range l.Magic {
		if rule.From == input {
			return rule, true
		}
	}

	return layoutMagicRule{}, false
}

// Finds all magic rules that will output a sequence.
func (l Layout) MatchMagicOutput(output string) []layoutMagicRule {
	rules := []layoutMagicRule{}

	for _, rule := range l.Magic {
		if rule.To == output {
			rules = append(rules, rule)
		}
	}

	return rules
}

// Mutates a layout, swapping the positions of two keys
func (l *Layout) SwapChars(letter1, letter2 rune) {
	idx1 := l.CharToKey[letter1]
	idx2 := l.CharToKey[letter2]

	l.Keys[idx1] = letter2
	l.Keys[idx2] = letter1

	l.CharToKey[letter1] = idx2
	l.CharToKey[letter2] = idx1
}

// TODO: check if this works well with taps+holds and layers
func (l *Layout) MirrorThumbs() {
	thumbYCoordinate := l.Board.GetRowsLength() - 1

	// put the coords in a set to prevent taphold pairs from incrementing the length by 2
	leftThumbCoords := make(map[int]struct{})
	rightThumbCoords := make(map[int]struct{})
	for _, key := range l.Board {
		if !key.IsThumb() || key.BoardCoord.Row != thumbYCoordinate {
			continue
		}
		if key.Finger == 4 {
			leftThumbCoords[key.BoardCoord.Column] = struct{}{}
		} else {
			rightThumbCoords[key.BoardCoord.Column] = struct{}{}
		}
	}
	leftThumbLength := len(leftThumbCoords)
	rightThumbLength := len(rightThumbCoords)

	for keyIdx, key := range l.Board {
		if !key.IsThumb() {
			continue
		}
		if key.Finger == 4 {
			l.Board[keyIdx].Finger = 5
			l.Board[keyIdx].BoardCoord.Column += rightThumbLength
		} else if key.Finger == 5 {
			l.Board[keyIdx].Finger = 4
			l.Board[keyIdx].BoardCoord.Column -= leftThumbLength
		}
	}
}

// Mirror swaps letter values between corresponding positions on the left and
// right hands, mirroring the layout left-over-right. Keys are paired outside-in
// per row (pinky-to-pinky, ring-to-ring, etc.). Layouts with asymmetric key
// counts per hand produce undefined results. Behavior is similar to cmini's
// mirror command.
func (l *Layout) Mirror() {
	// 	l.MirrorThumbs()

	// 	for y := range l.Board.GetRowsLength() {
	// 		row := l.Board.GetRow(y)

	// 		// Separate into left-hand and right-hand coordinate lists
	// 		leftCoords := []BoardCoordinate{}
	// 		rightCoords := []BoardCoordinate{}

	// 		for coord, key := range row {
	// 			if key.IsThumb {
	// 				// We already mirrord the thumbs so we can skip the final thumbs row

	// 				return
	// 			}
	// 			if key.IsLeftHand() {
	// 				leftCoords = append(leftCoords, coord)
	// 			} else {
	// 				rightCoords = append(rightCoords, coord)
	// 			}
	// 		}

	// 		// Sort both slices by X so we can pair them up reliably,
	// 		// because Go maps have no guaranteed iteration order.
	// 		slices.SortFunc(leftCoords, func(a, b BoardCoordinate) int {
	// 			return a.Column - b.Column
	// 		})
	// 		slices.SortFunc(rightCoords, func(a, b BoardCoordinate) int {
	// 			return a.Column - b.Column
	// 		})

	// 		// Pair outside-in: left[0] (pinky col) <-> right[last] (pinky col)
	// 		// Mimicking cmini's behavior here, e.g., keys outside the right pinky
	// 		// column are ignored (see cmini mirror graphite)
	// 		pairCount := min(len(leftCoords), len(rightCoords))
	// 		for i := range pairCount {
	// 			lCoord := leftCoords[i]
	// 			rCoord := rightCoords[len(leftCoords)-1-i]

	// 			lKey := l.Layout.Keys[lCoord]
	// 			rKey := l.Layout.Keys[rCoord]

	// 			// Swap just the letter values. Finger/physical coords stay
	// 			// with the slot.
	// 			lKey.Letter, rKey.Letter = rKey.Letter, lKey.Letter

	//			l.Layout.Keys[lCoord] = lKey
	//			l.Layout.Keys[rCoord] = rKey
	//		}
	//	}
}

func (l Layout) IndexFlat(values ...int) int {
	length := len(l.Keys)
	index := 0

	for i, value := range values {
		pow := 1
		for j := 0; j < len(values)-1-i; j++ {
			pow *= length
		}
		index += value * pow
	}

	return index
}

func (l Layout) GetMonogramStatsArray() [][]float64 {
	stats := make([][]float64, len(StatsDefns.MonogramStats))

	for statIndex, stat := range StatsDefns.MonogramStats {
		length := len(l.Board)
		stats[statIndex] = make([]float64, length)
		for i := range length {
			position := i

			stats[statIndex][position] = stat.GetStat(
				&l.Board, Monogram{KeyIndex(i)})
		}
	}

	return stats
}

func (l Layout) GetBigramStatsArray() [][]float64 {
	stats := make([][]float64, len(StatsDefns.BigramStats))
	length := len(l.Board)
	for statIndex := range StatsDefns.BigramStats {
		stats[statIndex] = make([]float64, length*length)
	}
	for i := range length {
		for j := range length {
			position := l.IndexFlat(i, j)
			bg := Bigram{KeyIndex(i), KeyIndex(j)}
			for statIndex, stat := range StatsDefns.BigramStats {
				if keepOriginalFingering[stat.Id] {
					stats[statIndex][position] = stat.GetStat(&l.Board, bg)
				}
			}
			restore := l.Board.setBestFingering([]KeyIndex{bg[0], bg[1]}, false)
			for statIndex, stat := range StatsDefns.BigramStats {
				if !keepOriginalFingering[stat.Id] {
					stats[statIndex][position] = stat.GetStat(&l.Board, bg)
				}
			}
			restore()
		}
	}
	return stats
}

func (l Layout) GetSkipgramStatsArray() [][]float64 {
	stats := make([][]float64, len(StatsDefns.SkipgramStats))
	length := len(l.Board)
	for statIndex := range StatsDefns.SkipgramStats {
		stats[statIndex] = make([]float64, length*length)
	}
	for i := range length {
		for j := range length {
			position := l.IndexFlat(i, j)
			bg := Bigram{KeyIndex(i), KeyIndex(j)}
			for statIndex, stat := range StatsDefns.SkipgramStats {
				if keepOriginalFingering[stat.Id] {
					stats[statIndex][position] = stat.GetStat(&l.Board, bg)
				}
			}
			restore := l.Board.setBestFingeringSkip([]KeyIndex{bg[0], bg[1]})
			for statIndex, stat := range StatsDefns.SkipgramStats {
				if !keepOriginalFingering[stat.Id] {
					stats[statIndex][position] = stat.GetStat(&l.Board, bg)
				}
			}
			restore()
		}
	}
	return stats
}

func (l Layout) GetTrigramStatsArray() [][]float64 {
	stats := make([][]float64, len(StatsDefns.TrigramStats))
	length := len(l.Board)
	for statIndex := range StatsDefns.TrigramStats {
		stats[statIndex] = make([]float64, length*length*length)
	}
	for i := range length {
		for j := range length {
			for k := range length {
				position := l.IndexFlat(i, j, k)
				tg := Trigram{KeyIndex(i), KeyIndex(j), KeyIndex(k)}
				for statIndex, stat := range StatsDefns.TrigramStats {
					if keepOriginalFingering[stat.Id] {
						stats[statIndex][position] = stat.GetStat(&l.Board, tg)
					}
				}
				restore := l.Board.setBestFingering([]KeyIndex{tg[0], tg[1], tg[2]}, true)
				for statIndex, stat := range StatsDefns.TrigramStats {
					if !keepOriginalFingering[stat.Id] {
						stats[statIndex][position] = stat.GetStat(&l.Board, tg)
					}
				}
				restore()
			}
		}
	}
	return stats
}

func GetIndexFromBigram(l int, t [2]int) int {
	return t[0]*l + t[1]
}

func GetIndexFromTrigram(l int, t [3]int) int {
	return (t[0]*l+t[1])*l + t[2]
}

func (l *Layout) CreatePositionNumberArray(mapping NumberLetterPair) {
	positionNumberArray := make([]int, len(mapping.LetterToNumber))

	for i, c := range mapping.NumberToLetter {
		positionNumberArray[i] = int(l.CharToKey[rune(c)])
	}

	l.PositionNumberArray = positionNumberArray
}

func (l *Layout) UpdatePositionNumberArray(i, j int) {
	l.PositionNumberArray[i], l.PositionNumberArray[j] =
		l.PositionNumberArray[j], l.PositionNumberArray[i]
}

type comboSource struct {
	Inputs []Combo
	Output string
	Layer  string
}

type Layout struct {
	Name      string
	Board     Board
	Keys      []rune
	CharToKey map[rune]KeyIndex

	// An array where the index is the number that represents a letter, and the value is its relevant
	// BoardKey position.
	PositionNumberArray []int

	PhysicalBoard struct {
		IsRowStaggered       bool
		MirrorLeftRowStagger bool
		RowOrColumnStagger   []float32
	}
	Combos []comboSource
	Magic  []layoutMagicRule
}
