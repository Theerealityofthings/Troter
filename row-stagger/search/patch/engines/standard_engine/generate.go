package standardengine

import (
	"math"

	"codeberg.org/zakkkk/mana2/core"
)

type engineCache struct {
	numberToLetter map[int]rune
	letterToNumber map[rune]int

	// All these freqs are gonna be in the format of: c0 * 30^2 + c1 * 30 + c2

	monogramFreq []int
	bigramFreq   []int
	skipgramFreq []int
	trigramFreq  []int

	intBigramsFromBigramSwap   map[[2]int][][2]int
	intSkipgramsFromBigramSwap map[[2]int][][2]int
	intTrigramsFromBigramSwap  map[[2]int][][3]int
}

func (e StandardEngine) CreateLetterNumberPairings(layout core.Layout, corpus core.LoadedCorpus) core.NumberLetterPair {
	standardCorpus := corpus.(StandardCorpus)

	numberToLetter := make(map[int]rune)
	letterToNumber := make(map[rune]int)

	number := 0
	for monogram := range standardCorpus.Monograms {
		letter := monogram[0]

		_, found := layout.CharToKey[letter]
		if !found {
			continue
		}

		numberToLetter[number] = letter
		letterToNumber[letter] = number

		number++
	}

	return core.NumberLetterPair{
		NumberToLetter: numberToLetter,
		LetterToNumber: letterToNumber,
	}
}

func (e StandardEngine) CreateEngineCache(layout core.Layout, corpus core.LoadedCorpus, letterNumberPairs core.NumberLetterPair) any {
	standardCorpus := corpus.(StandardCorpus)

	lengthOfIncludedMonograms := 0
	for monogram := range standardCorpus.Monograms {
		letter := monogram[0]

		_, found := layout.CharToKey[letter]
		if !found {
			continue
		}

		lengthOfIncludedMonograms++
	}

	monogramFreq := make([]int, lengthOfIncludedMonograms)
	bigramFreq := make([]int, int(math.Pow(float64(lengthOfIncludedMonograms), 2)))
	skipgramFreq := make([]int, int(math.Pow(float64(lengthOfIncludedMonograms), 2)))
	trigramFreq := make([]int, int(math.Pow(float64(lengthOfIncludedMonograms), 3)))

	// Need to populate these ngramFreq slices now.

	indexFlat := func(input []int) int {
		location := 0
		for i, value := range input {
			pow := 1
			for j := 0; j < len(input)-1-i; j++ {
				pow *= lengthOfIncludedMonograms
			}
			location += value * pow
		}
		return location
	}

	ngramToInt := func(input []rune) int {
		letters := make([]int, 0, len(input))

		for _, letter := range input {
			letters = append(letters, letterNumberPairs.LetterToNumber[letter])
		}

		return indexFlat(letters)
	}

	for monogram, freq := range standardCorpus.Monograms {
		// Tetra fix: characters that are not on the layout have no number (the map lookup gives
		// 0), so without this check their counts overwrote the count of the letter numbered 0,
		// a different letter on every run: improve and generate then scored that letter's
		// reach, finger load and hand balance with the wrong count (the full score was right)
		if _, ok := layout.CharToKey[monogram[0]]; !ok {
			continue
		}
		monogramFreq[ngramToInt([]rune{monogram[0]})] = freq
	}

	for bigram, freq := range standardCorpus.Bigrams {
		if _, ok := layout.CharToKey[bigram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[bigram[1]]; !ok {
			continue
		}
		bigramFreq[ngramToInt([]rune{bigram[0], bigram[1]})] = freq
	}

	for skipgram, freq := range standardCorpus.Skipgrams {
		if _, ok := layout.CharToKey[skipgram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[skipgram[1]]; !ok {
			continue
		}
		skipgramFreq[ngramToInt([]rune{skipgram[0], skipgram[1]})] = freq
	}

	for trigram, freq := range standardCorpus.Trigrams {
		if _, ok := layout.CharToKey[trigram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[trigram[1]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[trigram[2]]; !ok {
			continue
		}
		trigramFreq[ngramToInt([]rune{trigram[0], trigram[1], trigram[2]})] = freq
	}

	return engineCache{
		numberToLetter: letterNumberPairs.NumberToLetter,
		letterToNumber: letterNumberPairs.LetterToNumber,

		monogramFreq: monogramFreq,
		bigramFreq:   bigramFreq,
		skipgramFreq: skipgramFreq,
		trigramFreq:  trigramFreq,

		intBigramsFromBigramSwap:   getIntBigramsFromSwap(layout, corpus, letterNumberPairs),
		intSkipgramsFromBigramSwap: getIntSkipgramsFromSwap(layout, corpus, letterNumberPairs),
		intTrigramsFromBigramSwap:  getIntTrigramsFromSwap(layout, corpus, letterNumberPairs),
	}
}

func (e StandardEngine) GetNewMonogramStats(
	layout core.Layout, corpus core.LoadedCorpus,
	keysToStat [][]float64, cache core.MonogramGenCache, totals []float64,
	intCharsSwap [2]int,
	includedStats []int,
	engineCacheAny any,
) {
	ec, _ := engineCacheAny.(engineCache)

	for _, monogram := range intCharsSwap {
		freq := float64(ec.monogramFreq[monogram])

		vals := cache[monogram]

		for _, si := range includedStats {
			nv := keysToStat[si][layout.PositionNumberArray[monogram]] * freq
			totals[si] += nv - vals[si]
			vals[si] = nv
		}
	}
}

func (e StandardEngine) GetNewBigramStats(
	layout core.Layout,
	loadedCorpus core.LoadedCorpus,
	keysToStat [][]float64,
	cache core.BigramGenCache,
	totals []float64,
	intCharsSwap [2]int,
	includedStats []int,
	engineCacheAny any,
) {
	ec, _ := engineCacheAny.(engineCache)

	for _, bigram := range ec.intBigramsFromBigramSwap[intCharsSwap] {
		bigramIndex := core.GetIndexFromBigram(len(ec.numberToLetter), bigram)

		freq := float64(ec.bigramFreq[bigramIndex])
		if freq == 0 {
			panic("unreachable")
		}

		pos := core.GetIndexFromBigram(
			len(layout.Keys),
			[2]int{
				layout.PositionNumberArray[bigram[0]],
				layout.PositionNumberArray[bigram[1]],
			},
		)

		vals := cache[bigramIndex]

		for _, si := range includedStats {
			nv := keysToStat[si][pos] * freq
			totals[si] += nv - vals[si]
			vals[si] = nv
		}
		if vals == nil {
			panic("unreachable")
		}
	}
}

func (e StandardEngine) GetNewSkipgramStats(
	layout core.Layout,
	loadedCorpus core.LoadedCorpus,
	keysToStat [][]float64,
	cache core.SkipgramGenCache,
	totals []float64,
	intCharsSwap [2]int,
	includedStats []int,
	engineCacheAny any,
) {
	ec, _ := engineCacheAny.(engineCache)

	for _, skipgram := range ec.intSkipgramsFromBigramSwap[intCharsSwap] {
		skipgramIndex := core.GetIndexFromBigram(len(ec.numberToLetter), skipgram)

		freq := float64(ec.skipgramFreq[skipgramIndex])
		if freq == 0 {
			panic("unreachable")
		}

		pos := core.GetIndexFromBigram(
			len(layout.Keys),
			[2]int{
				layout.PositionNumberArray[skipgram[0]],
				layout.PositionNumberArray[skipgram[1]],
			},
		)

		vals := cache[skipgramIndex]

		for _, si := range includedStats {
			nv := keysToStat[si][pos] * freq
			totals[si] += nv - vals[si]
			vals[si] = nv
		}
		if vals == nil {
			panic("unreachable")
		}
	}
}

func (e StandardEngine) GetNewTrigramStats(
	layout core.Layout,
	loadedCorpus core.LoadedCorpus,
	keysToStat [][]float64,
	cache core.TrigramGenCache,
	totals []float64,
	intCharsSwap [2]int,
	includedStats []int,
	engineCacheAny any,
) {
	ec, _ := engineCacheAny.(engineCache)

	for _, trigram := range ec.intTrigramsFromBigramSwap[intCharsSwap] {
		trigramIndex := core.GetIndexFromTrigram(len(ec.numberToLetter), trigram)

		freq := float64(ec.trigramFreq[trigramIndex])
		if freq == 0 {
			panic("unreachable")
		}

		pos := core.GetIndexFromTrigram(
			len(layout.Keys),
			[3]int{
				layout.PositionNumberArray[trigram[0]],
				layout.PositionNumberArray[trigram[1]],
				layout.PositionNumberArray[trigram[2]],
			},
		)

		vals := cache[trigramIndex]

		for _, si := range includedStats {
			nv := keysToStat[si][pos] * freq
			totals[si] += nv - vals[si]
			vals[si] = nv
		}
		if vals == nil {
			panic("unreachable")
		}
	}
}

func getIntBigramsFromSwap(layout core.Layout, corpus core.LoadedCorpus, mappings core.NumberLetterPair) map[[2]int][][2]int {
	standardCorpus, ok := corpus.(StandardCorpus)
	if !ok {
		panic("An incorrect corpus format was provided to the standard engine.")
	}

	chars := make([]int, 0, len(layout.Keys))
	for _, char := range layout.Keys {
		chars = append(chars, mappings.LetterToNumber[char])
	}

	charToBigrams := make(map[int][][2]int)
	for _, char := range chars {
		charToBigrams[char] = [][2]int{}
	}

	for bigram, freq := range standardCorpus.Bigrams {
		if freq == 0 {
			continue
		}
		if _, ok := layout.CharToKey[bigram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[bigram[1]]; !ok {
			continue
		}

		for _, r := range bigram {
			charToBigrams[mappings.LetterToNumber[r]] =
				append(charToBigrams[mappings.LetterToNumber[r]],
					[2]int{mappings.LetterToNumber[bigram[0]],
						mappings.LetterToNumber[bigram[1]]})
		}
	}

	result := make(map[[2]int][][2]int)

	for i := 0; i < len(chars); i++ {
		for j := 0; j < len(chars); j++ {
			c1 := chars[i]
			c2 := chars[j]

			bigramsC1 := charToBigrams[c1]

			bigramsC2Only := [][2]int{}
			for _, bigram := range charToBigrams[c2] {
				containsC1 := bigram[0] == c1 || bigram[1] == c1
				if !containsC1 {
					bigramsC2Only = append(bigramsC2Only, bigram)
				}
			}

			combined := make([][2]int, 0, len(bigramsC1)+len(bigramsC2Only))
			combined = append(combined, bigramsC1...)
			combined = append(combined, bigramsC2Only...)

			result[[2]int{c1, c2}] = combined
		}
	}

	return result
}

func getIntSkipgramsFromSwap(layout core.Layout, corpus core.LoadedCorpus, mappings core.NumberLetterPair) map[[2]int][][2]int {
	standardCorpus, ok := corpus.(StandardCorpus)
	if !ok {
		panic("An incorrect corpus format was provided to the standard engine.")
	}

	chars := make([]int, 0, len(layout.Keys))
	for _, char := range layout.Keys {
		chars = append(chars, mappings.LetterToNumber[char])
	}

	charToSkipgrams := make(map[int][][2]int)
	for _, char := range chars {
		charToSkipgrams[char] = [][2]int{}
	}

	for skipgram, freq := range standardCorpus.Skipgrams {
		if freq == 0 {
			continue
		}
		if _, ok := layout.CharToKey[skipgram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[skipgram[1]]; !ok {
			continue
		}

		for _, r := range skipgram {
			charToSkipgrams[mappings.LetterToNumber[r]] =
				append(charToSkipgrams[mappings.LetterToNumber[r]],
					[2]int{mappings.LetterToNumber[skipgram[0]],
						mappings.LetterToNumber[skipgram[1]]})
		}
	}

	result := make(map[[2]int][][2]int)

	for i := 0; i < len(chars); i++ {
		for j := 0; j < len(chars); j++ {
			c1 := chars[i]
			c2 := chars[j]

			skipgramsC1 := charToSkipgrams[c1]

			skipgramsC2Only := [][2]int{}
			for _, skipgram := range charToSkipgrams[c2] {
				containsC1 := skipgram[0] == c1 || skipgram[1] == c1
				if !containsC1 {
					skipgramsC2Only = append(skipgramsC2Only, skipgram)
				}
			}

			combined := make([][2]int, 0, len(skipgramsC1)+len(skipgramsC2Only))
			combined = append(combined, skipgramsC1...)
			combined = append(combined, skipgramsC2Only...)

			result[[2]int{c1, c2}] = combined
		}
	}

	return result
}

func getIntTrigramsFromSwap(layout core.Layout, corpus core.LoadedCorpus, mappings core.NumberLetterPair) map[[2]int][][3]int {
	// everyone say thank you oxeylyzer
	standardCorpus, ok := corpus.(StandardCorpus)
	if !ok {
		panic("An incorrect corpus format was provided to the standard engine.")
	}

	// get all unique characters from the layout
	chars := make([]int, 0, len(layout.Keys))
	for _, char := range layout.Keys {
		chars = append(chars, mappings.LetterToNumber[char])
	}

	charToTrigrams := make(map[int][][3]int)
	for _, char := range chars {
		charToTrigrams[char] = [][3]int{}
	}

	for trigram := range standardCorpus.Trigrams {
		// Skip trigrams with characters not on the layout
		if _, ok := layout.CharToKey[trigram[0]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[trigram[1]]; !ok {
			continue
		}
		if _, ok := layout.CharToKey[trigram[2]]; !ok {
			continue
		}

		for _, r := range trigram {
			charToTrigrams[mappings.LetterToNumber[r]] =
				append(charToTrigrams[mappings.LetterToNumber[r]],
					[3]int{mappings.LetterToNumber[trigram[0]],
						mappings.LetterToNumber[trigram[1]],
						mappings.LetterToNumber[trigram[2]]})
		}
	}

	result := make(map[[2]int][][3]int)

	for i := 0; i < len(chars); i++ {
		for j := 0; j < len(chars); j++ {
			c1 := chars[i]
			c2 := chars[j]

			// get trigrams containing c1
			trigramsC1 := charToTrigrams[c1]

			// get trigrams containing c2 but not c1 (to avoid duplicates)
			trigramsC2Only := [][3]int{}
			for _, trigram := range charToTrigrams[c2] {
				containsC1 := trigram[0] == c1 || trigram[1] == c1 || trigram[2] == c1
				if !containsC1 {
					trigramsC2Only = append(trigramsC2Only, trigram)
				}
			}

			combined := make([][3]int, 0, len(trigramsC1)+len(trigramsC2Only))
			combined = append(combined, trigramsC1...)
			combined = append(combined, trigramsC2Only...)

			result[[2]int{c1, c2}] = combined
		}
	}

	return result
}
