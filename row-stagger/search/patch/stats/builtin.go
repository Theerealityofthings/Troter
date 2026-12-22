package stats

import "codeberg.org/zakkkk/mana2/core"

func init() {
	// Monogram stats
	monogramStat{
		Id: "finger-usage",
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			return 100
		},
		Visible:      false,
		IsPercentage: true,
	}.getForEachFinger().addAll()

	monogramStat{
		Id:           "offpinky",
		ViewingName:  "Off pinky",
		Visible:      false,
		IsPercentage: true,
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			key := (*board)[ngram[0]]
			// T6 (21 Dec): the pinky alt key (home row, outer column) counts as off the home row too
			outer := key.BoardCoord.Row == 1 && (key.BoardCoord.Column == 0 || key.BoardCoord.Column == 11)
			return 100 * boolToF((key.BoardCoord.Row != 1 || outer) && (key.Finger == 0 || key.Finger == 9))
		},
	}.add()

	// Tetra T5 (21 Dec): a bottom-row press costs more than a top-row press for every finger, beyond
	// its distance (136M-keystroke data, accurate typists, keys pressed by a known finger): the extra
	// share of presses on the bottom row (thumbs not counted).
	monogramStat{
		Id:           "bottomrow",
		ViewingName:  "Bottom row",
		Visible:      false,
		IsPercentage: true,
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			key := (*board)[ngram[0]]
			return 100 * boolToF(key.BoardCoord.Row == 2 && !key.IsThumb())
		},
	}.add()

	monogramStat{
		Id:           "pinkyringcurl",
		ViewingName:  "Pinky/Ring Curl",
		Visible:      false,
		IsPercentage: true,
		GetStat: func(board *core.Board, ngram core.Monogram) float64 {
			key := (*board)[ngram[0]]
			return 100 * boolToF(
				key.BoardCoord.Row == 2 && // This will probably not work for column stagger boards because the the physical y coordinate might be different.
					(key.Finger == 0 || key.Finger == 9 || key.Finger == 1 || key.Finger == 8))
		},
	}.add()

	// Bigram/Skipgram stats
	bigramStat{
		Id: "sfb",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return boolToF(board.IsSfb(ngram)) * 100
		},
		ViewingName:  "Same Finger",
		Visible:      true,
		IsPercentage: true,
	}.add().getSkipgramStatWithName("sfs").add()

	bigramStat{
		Id: "sfbw",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return board.WeightedSfb(ngram)
		},
		ViewingName: "Weighted",
		IsSubStat:   true,
		Visible:     true,
	}.add().getSkipgramStatWithName("sfsw").add()

	bigramStat{
		Id: "skb",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return boolToF(board.IsSkb(ngram)) * 100
		},
		ViewingName:  "Same Key",
		Visible:      true,
		IsPercentage: true,
	}.add().getSkipgramStatWithName("sks").add()

	bigramStat{
		Id: "lsb",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return board.StretchRating(ngram)
		},
		ViewingName:  "Stretch",
		Visible:      true,
		IsPercentage: false,
	}.add().getSkipgramStatWithName("lss").add()

	// T6 (21 Dec): a same-hand pair on two fingers that moves toward the index. In the 136M data
	// (accurate fast/mid QWERTY typists, keys with reliable fingering) such a pair is 14.6 ms faster
	// than the same pair moving outward (0.28 of a same finger pair).
	bigramStat{
		Id: "inpair",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			a, b := (*board)[ngram[0]], (*board)[ngram[1]]
			if a.IsThumb() || b.IsThumb() || a.Finger == b.Finger || (a.Finger <= 4) != (b.Finger <= 4) {
				return 0
			}
			if a.Finger <= 4 {
				return 100 * boolToF(b.Finger > a.Finger)
			}
			return 100 * boolToF(b.Finger < a.Finger)
		},
		ViewingName:  "Inward pair",
		Visible:      false,
		IsPercentage: true,
	}.add()

	bigramStat{
		Id: "vsb",
		GetStat: func(board *core.Board, ngram core.Bigram) float64 {
			return board.ScissorRating(ngram)
		},
		ViewingName:  "Scissor",
		Visible:      true,
		IsPercentage: false,
	}.add().getSkipgramStatWithName("vss").add()

	// Trigram Stats

	trigramStat{
		Id: "alt",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsAlternation(ngram)) * 100
		},
		ViewingName:  "Alternation",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "altsfs",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsAlternationSfs(ngram)) * 100
		},
		ViewingName:  "Alt & SFS",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirect",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirect(ngram)) * 100
		},
		ViewingName:  "Redirect Total",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectindexless",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectIndexless(ngram)) * 100
		},
		ViewingName:  "Indexless",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectpinky",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectPinky(ngram)) * 100
		},
		ViewingName:  "Pinky",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectsfs",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectSfs(ngram)) * 100
		},
		ViewingName:  "Red & SFS",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectpinkysfs",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectPinkySfs(ngram)) * 100
		},
		ViewingName:  "Pinky & SFS",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectweak",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectWeak(ngram)) * 100
		},
		ViewingName:  "Weak",
		Visible:      false,
		IsPercentage: true,
		IsThumbStat:  true,
		// IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "redirectsfsweak",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsRedirectSfsWeak(ngram)) * 100
		},
		ViewingName:  "Weak & SFS",
		Visible:      false,
		IsPercentage: true,
		IsThumbStat:  true,
		// IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "roll",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			if board.IsInroll2(ngram) || board.IsInroll3(ngram) || board.IsOutroll2(ngram) || board.IsOutroll3(ngram) {
				return 100
			} else {
				return 0
			}
		},
		ViewingName:  "Roll Total",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "inroll2",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsInroll2(ngram)) * 100
		},
		ViewingName:  "Inroll2",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "outroll2",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsOutroll2(ngram)) * 100
		},
		ViewingName:  "Outroll2",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "inroll3",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsInroll3(ngram)) * 100
		},
		ViewingName:  "Inroll3",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "outroll3",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsOutroll3(ngram)) * 100
		},
		ViewingName:  "Outroll3",
		Visible:      true,
		IsPercentage: true,
		IsThumbStat:  true,
		IsSubStat:    true,
	}.add().getNoThumbsStat().add()

	trigramStat{
		Id: "goodroll",
		GetStat: func(board *core.Board, ngram core.Trigram) float64 {
			return boolToF(board.IsGoodRoll(ngram)) * 100
		},
		IsPercentage: true,
		IsThumbStat:  true,
	}.add().getNoThumbsStat().add()
}
