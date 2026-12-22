package core

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"github.com/tidwall/jsonc"
)

type LayoutFileMagicRule struct {
	Input  string `json:"inputs"`
	Output string `json:"output"`
}

type layoutFileMagic struct {
	MagicKeys []string              `json:"magicKeys"`
	Rules     []LayoutFileMagicRule `json:"rules"`
}

type layoutFileCombo struct {
	Inputs []string `json:"inputs"`
	Output string   `json:"output"`
}

type LayoutBoard struct {
	IsRowStaggered       bool      `json:"isRowStaggered"`
	MirrorLeftRowStagger bool      `json:"mirrorLeftRowStagger"`
	SplitAngle           float64   `json:"splitAngle"`
	RowOrColumnStagger   []float32 `json:"rowOrColumnStagger"`
}

type LayoutFile struct {
	Layout struct {
		Fingers []string  `json:"fingers"`
		Thumbs  [2]string `json:"thumbs"`
	} `json:"layout"`

	Fingermap []string `json:"fingermap"`

	Board LayoutBoard `json:"board"`

	// Tetra extensions (all optional):
	// physical: exact key centres per row, one [x, y] per token in "fingers" (skips included), in u.
	// thumbPhysical: same for the two thumb strings.
	// altFingermap: same shape as fingermap, a second finger that can press the key, or "-".
	Physical      [][][2]float32  `json:"physical,omitempty"`
	ThumbPhysical [2][][2]float32 `json:"thumbPhysical,omitempty"`
	AltFingermap  []string        `json:"altFingermap,omitempty"`
	// scissorRowPitch (u): when > 0 the scissor stat measures rows, not physical y.
	ScissorRowPitch float32 `json:"scissorRowPitch,omitempty"`
	// fingerDriftMM: splay, [pinky, ring, middle, index]: how far (mm) each fingertip drifts
	// toward the pinky side when it reaches one row up (and back the other way one row down).
	// Negative = toward the thumb (the index). Empty = no splay.
	FingerDriftMM []float32 `json:"fingerDriftMM,omitempty"`

	Combos []layoutFileCombo `json:"combos,omitempty"`

	Layers []struct {
		Name   string            `json:"name"`
		Layer  []string          `json:"layer"`
		Magic  layoutFileMagic   `json:"magic"`
		Combos []layoutFileCombo `json:"combos"`
	} `json:"layers"`

	Magic layoutFileMagic `json:"magic"`
}

const (
	tokenString int = iota
	tokenOpenParen
	tokenCloseParen
	tokenOpenAngle
	tokenCloseAngle
)

type token struct {
	location int
	line     string
	// Maybe not the best idea to store each line with each token? But this is small scale so should be fine.

	tokenType int
	value     string
}

func tokeniseLayoutFileRow(row string) []token {
	tokens := []token{}
	runes := []rune(row)

	stringSoFar := []rune{}
	for index, currentRune := range runes {
		createAndAppendToken := func(tokens *[]token, tokenType int, value string) {
			*tokens = append(*tokens, token{
				location:  index,
				line:      row,
				tokenType: tokenType,
				value:     value,
			})
		}

		switch currentRune {
		case '(':
			if index+1 < len(runes) && runes[index+1] != ' ' {
				createAndAppendToken(&tokens, tokenOpenParen, "(")
			} else {
				createAndAppendToken(&tokens, tokenString, "(")
			}

		case ')':
			if index > 0 && runes[index-1] != ' ' {
				createAndAppendToken(&tokens, tokenCloseParen, ")")
			} else {
				createAndAppendToken(&tokens, tokenString, ")")
			}

		case '<':
			if index+1 < len(runes) && runes[index+1] != ' ' {
				createAndAppendToken(&tokens, tokenOpenAngle, "<")
			} else {
				createAndAppendToken(&tokens, tokenString, "<")
			}

		case '>':
			if index > 0 && runes[index-1] != ' ' {
				createAndAppendToken(&tokens, tokenCloseAngle, ">")
			} else {
				createAndAppendToken(&tokens, tokenString, ">")
			}

		case ' ':

		default:
			stringSoFar = append(stringSoFar, currentRune)

			if index+1 >= len(runes) || runes[index+1] == ')' || runes[index+1] == '>' || runes[index+1] == ' ' {
				createAndAppendToken(&tokens, tokenString, string(stringSoFar))

				stringSoFar = []rune{}
			}
		}
	}

	return tokens
}

type layoutRowNode struct {
	token    token
	children []*layoutRowNode
}

func tokenError(tok token, reason string) error {
	errorString := "An error occurred whilst parsing a layout file.\n"
	errorString += reason + ": " + tok.value + " [of type " + strconv.Itoa(tok.tokenType) + "]\n"
	errorString += tok.line + "\n"
	errorString += strings.Repeat(" ", tok.location-len(tok.value)+1) + strings.Repeat("^", len(tok.value)) + " Found here"
	return fmt.Errorf("%s", errorString)
}

func parseList(tokens []token, position int, opening *token) (*layoutRowNode, int, error) {
	children := make([]*layoutRowNode, 0)

	for position < len(tokens) {
		tok := tokens[position]
		if len([]rune(tok.value)) > 1 {
			if tok.value == "space" {
				tok.value = " "
			} else if []rune(tok.value)[0] == '$' {
			} else if tok.value == "repeat" {
			} else if tok.value == "skip" {
				tok.value = ""
			} else {
				errString := "Unrecognisable word"
				if len([]rune(tok.value)) == 2 {
					errString += fmt.Sprintf(". Did you mean \"%c %c\"", []rune(tok.value)[0], []rune(tok.value)[1])
				}
				return nil, -1, tokenError(tok, errString)
			}
		}

		if tok.tokenType == tokenOpenParen || tok.tokenType == tokenOpenAngle {
			sub, nextPosition, err := parseList(tokens, position+1, &tok)
			if err != nil {
				return nil, -1, err
			}

			children = append(children, sub)
			position = nextPosition
			continue
		}

		if tok.tokenType == tokenCloseParen || tok.tokenType == tokenCloseAngle {
			if (opening.tokenType == tokenOpenParen && tok.tokenType != tokenCloseParen) ||
				(opening.tokenType == tokenOpenAngle && tok.tokenType != tokenCloseAngle) {
				return nil, 0, tokenError(tok, "Unexpected closing character")
			}

			return &layoutRowNode{token: *opening, children: children}, position + 1, nil
		}

		children = append(children, &layoutRowNode{token: tok})
		position++
	}

	if opening.tokenType != 0 { // Double check this line
		return nil, 0, tokenError(*opening, "Unclosed opening token")
	}

	return &layoutRowNode{ // Returning the root
		children: children,
	}, position, nil
}

func parsingLayoutFileRow(tokens []token) (*layoutRowNode, error) {
	node, pos, err := parseList(tokens, 0, &token{})
	if err != nil {
		return nil, err
	}
	if pos != len(tokens) {
		return nil, fmt.Errorf("Unexpected tokens at end (pos=%d/%d): %v", pos, len(tokens), tokens[pos:])
	}
	return node, nil
}

func createTapHoldFromNode(
	node *layoutRowNode,
	coordinate BoardCoordinate,
	directionalMagicKeys map[BoardCoordinate]string,
	// different hand + coordinate -> string
) (tap, hold rune, err error) {
	switch node.token.tokenType {
	case tokenString:
		// TODO: check this works always
		if len([]rune(node.token.value)) != 1 && node.token.value != "space" && node.token.value != "" {
			return EmptyChar, EmptyChar, tokenError(node.token, "A key may only output a single character")
		} else if node.token.value == "" {
			return EmptyChar, EmptyChar, nil
		}
		return ([]rune(node.token.value)[0]), EmptyChar, nil

	case tokenOpenAngle:
		if (len(node.children)) != 2 {
			return EmptyChar, EmptyChar, tokenError(node.token, "Directionals must have exactly 2 items")
		}

		if node.children[0].token.tokenType == tokenOpenAngle || node.children[1].token.tokenType == tokenOpenAngle {
			return EmptyChar, EmptyChar, tokenError(node.children[0].token, "Cannot have a directional inside another")
		}

		if node.children[0].token.tokenType == tokenOpenParen || node.children[1].token.tokenType == tokenOpenParen {
			return EmptyChar, EmptyChar, tokenError(node.children[0].token, "Cannot have a tap hold inside a directional, consider re-arranging")
		}

		directionalMagicKeys[coordinate] = node.children[1].token.value
		if len(node.token.value) != 1 {
			return EmptyChar, EmptyChar, tokenError(node.token, "A key may only output a single character")
		}
		return ([]rune(node.children[0].token.value)[0]), EmptyChar, nil

	case tokenOpenParen:
		if (len(node.children)) != 2 {
			return EmptyChar, EmptyChar, tokenError(node.token, "Tap holds must have exactly 2 items")
		}

		if node.children[0].token.tokenType == tokenOpenParen || node.children[1].token.tokenType == tokenOpenParen {
			return EmptyChar, EmptyChar, tokenError(node.children[0].token, "Cannot have a tap hold inside another")
		}

		if node.children[1].token.tokenType == tokenOpenAngle {
			return EmptyChar, EmptyChar, tokenError(node.children[1].token, "Cannot have directionals on a hold")
		}

		child := node.children[0]
		firstChildIsDirectional := child.token.tokenType == tokenOpenAngle
		if !firstChildIsDirectional {
			if len([]rune(child.token.value)) != 1 {
				return EmptyChar, EmptyChar, tokenError(child.token, "A key may only output a single character")
			}
			if len([]rune(node.children[1].token.value)) != 1 {
				return EmptyChar, EmptyChar, tokenError(node.children[1].token, "A key may only output a single character")
			}
			return ([]rune(child.token.value)[0]), ([]rune(node.children[1].token.value)[0]), nil
		}

		if len(child.children) != 2 {
			return EmptyChar, EmptyChar, tokenError(child.token, "Directionals must have exactly 2 items")
		}

		for i := range 2 {
			if child.children[i].token.tokenType != tokenString {
				return EmptyChar, EmptyChar, tokenError(child.children[i].token, "Can only nest 1 directional in a tap hold, or vice versa")
			}
		}

		directionalMagicKeys[coordinate] = child.children[1].token.value
		if len([]rune(node.children[0].token.value)) != 1 {
			return EmptyChar, EmptyChar, tokenError(node.children[0].token, "A key may only output a single character")
		}
		return ([]rune(child.children[0].token.value)[0]), EmptyChar, nil
	}

	return EmptyChar, EmptyChar, tokenError(node.token, "TODO: fix")
}

func addKeyToLayout(layout *Layout, lettersSeenSoFar *map[rune]struct{}, coordToKeyIdx *map[BoardCoordinate][]KeyIndex, keyTap, keyHold rune, finger int, boardCoord BoardCoordinate, physicalCoord PhysicalCoordinate) error {
	if keyTap != EmptyChar {
		if _, found := (*lettersSeenSoFar)[keyTap]; found {
			return fmt.Errorf("Duplicate keys are not allowed (%v). If you need them, implement them through magic", string(keyTap))
		}
		(*lettersSeenSoFar)[keyTap] = struct{}{}
		(*coordToKeyIdx)[boardCoord] = append((*coordToKeyIdx)[boardCoord], KeyIndex(len(layout.Keys)))
		layout.Board = append(layout.Board, BoardKey{BoardCoord: boardCoord, PhysicalCoord: physicalCoord, Finger: finger, IsHold: false})
		layout.Keys = append(layout.Keys, keyTap)
	}
	if keyHold != EmptyChar {
		if _, found := (*lettersSeenSoFar)[keyHold]; found {
			return fmt.Errorf("Duplicate keys are not allowed (%v). If you need them, implement them through magic", string(keyHold))
		}
		(*lettersSeenSoFar)[keyHold] = struct{}{}
		(*coordToKeyIdx)[boardCoord] = append((*coordToKeyIdx)[boardCoord], KeyIndex(len(layout.Keys)))
		layout.Board = append(layout.Board, BoardKey{BoardCoord: boardCoord, PhysicalCoord: physicalCoord, Finger: finger, IsHold: true})
		layout.Keys = append(layout.Keys, keyHold)
	}
	return nil
}

func addFingersToLayout(layout *Layout, fingers, fingermap []string, lettersSeenSoFar *map[rune]struct{}, directionalMagicKeys map[BoardCoordinate]string, coordToKeyIdx *map[BoardCoordinate][]KeyIndex) error {
	for y, fingerRow := range fingers {
		rowString := strings.TrimSpace(fingerRow)
		rowTokens := tokeniseLayoutFileRow(rowString)
		root, err := parsingLayoutFileRow(rowTokens)
		if err != nil {
			return err
		}

		for x, element := range root.children {
			coordinate := BoardCoordinate{Column: x, Row: y}

			newKeyTap, newKeyHold, err := createTapHoldFromNode(element, coordinate, directionalMagicKeys)
			if err != nil {
				return err
			}

			if newKeyTap == EmptyChar && newKeyHold == EmptyChar {
				// A skip was used on the layout file, being turned into a "", which is an EmptyChar
				continue
			}

			err = addKeyToLayout(layout, lettersSeenSoFar, coordToKeyIdx, newKeyTap, newKeyHold, -1, coordinate, PhysicalCoordinate{0, 0})
			if err != nil {
				return tokenError(element.token, err.Error())
			}
		}
	}

	return nil
}

func addThumbsToLayout(layout *Layout, thumbs [2]string, lettersSeenSoFar *map[rune]struct{}, directionalMagicKeys map[BoardCoordinate]string, coordToKeyIdx *map[BoardCoordinate][]KeyIndex) error {
	thumbYCoordinate := layout.Board.GetRowsLength()

	for hand, thumbRow := range thumbs {
		rowString := strings.TrimSpace(thumbRow)
		rowTokens := tokeniseLayoutFileRow(rowString)
		root, err := parsingLayoutFileRow(rowTokens)
		if err != nil {
			return err
		}

		for x, element := range root.children {
			var finger int
			switch hand {
			case 0:
				finger = 4
			case 1:
				finger = 5
			default:
				// This does not actually run, due to the jsonc library
				return tokenError(element.token, "Can only contain up to two thumbs")
			}

			coordinate := BoardCoordinate{Column: x, Row: thumbYCoordinate}
			if hand%2 != 0 {
				currentRowLength := len(strings.Fields(strings.TrimSpace(thumbs[0])))
				coordinate.Column += currentRowLength
			}

			keyTap, keyHold, err := createTapHoldFromNode(element, coordinate, directionalMagicKeys)
			if err != nil {
				return err
			}

			if keyTap == EmptyChar && keyHold == EmptyChar {
				// A skip was used on the layout file, being turned into a "", which is an EmptyChar
				continue
			}

			err = addKeyToLayout(layout, lettersSeenSoFar, coordToKeyIdx, keyTap, keyHold, finger, coordinate, PhysicalCoordinate{float32(coordinate.Column), float32(coordinate.Row)})

			if err != nil {
				return tokenError(element.token, err.Error())
			}
		}
	}

	return nil
}

func addFingerMap(layout *Layout, fingermap []string, coordToKeyIdx map[BoardCoordinate][]KeyIndex) error {
	for fingerRow := range fingermap {
		for keyX, fingerString := range strings.Fields(strings.TrimSpace(fingermap[fingerRow])) {
			finger, err := strconv.Atoi(fingerString)
			if err != nil {
				return fmt.Errorf("An error occured whilst parsing a finger map.\n%s is not a valid number:\n%s\n", fingerString, fingermap[fingerRow])
			}

			coordinate := BoardCoordinate{Column: keyX, Row: fingerRow}

			for _, keyIdx := range coordToKeyIdx[coordinate] {
				if layout.Board[keyIdx].BoardCoord == coordinate {
					layout.Board[keyIdx].Finger = finger
				}
			}
		}
	}

	return nil
}

func getCharToKey(layout *Layout) {
	layout.CharToKey = make(map[rune]KeyIndex, len(layout.Board))
	for i := range layout.Board {
		layout.CharToKey[layout.Keys[i]] = KeyIndex(i)
	}
}

func addBoardShape(layout *Layout, fingermap []string, board LayoutBoard, physical [][][2]float32, coordToKeyIdx map[BoardCoordinate][]KeyIndex) error {
	// we will use the fingermap for the board shape
	layout.PhysicalBoard.IsRowStaggered = board.IsRowStaggered
	layout.PhysicalBoard.MirrorLeftRowStagger = board.MirrorLeftRowStagger
	layout.PhysicalBoard.RowOrColumnStagger = board.RowOrColumnStagger

	if len(physical) > 0 {
		for fingerRow, row := range physical {
			for x, xy := range row {
				coordinate := BoardCoordinate{Column: x, Row: fingerRow}
				for _, idx := range coordToKeyIdx[coordinate] {
					layout.Board[idx].PhysicalCoord = PhysicalCoordinate{X: xy[0], Y: xy[1]}
				}
			}
		}
		return nil
	}

	for fingerRow := range fingermap {
		for key := range strings.Fields(strings.TrimSpace(fingermap[fingerRow])) {
			coordinate := BoardCoordinate{Column: key, Row: fingerRow}

			for _, layoutKeyIdx := range coordToKeyIdx[coordinate] {
				layoutKey := layout.Board[layoutKeyIdx]
				if layout.PhysicalBoard.IsRowStaggered {
					if len(layout.PhysicalBoard.RowOrColumnStagger)-1 < coordinate.Row {
						return fmt.Errorf("An error occurred whilst parsing the layout shape.\nFor row staggered layouts the number of entries for `rowOrColumnStagger` must match the height of the layout.")
					}

					if !layout.PhysicalBoard.MirrorLeftRowStagger {
						layoutKey.PhysicalCoord.X = layout.PhysicalBoard.RowOrColumnStagger[coordinate.Row] + float32(coordinate.Column)
						layoutKey.PhysicalCoord.Y = float32(coordinate.Row)
					} else {
						layoutKey.PhysicalCoord.X = float32(2*(fingerRow%2)-1)*layout.PhysicalBoard.RowOrColumnStagger[coordinate.Row] +
							float32(coordinate.Column)
						layoutKey.PhysicalCoord.Y = float32(coordinate.Row)
					}
				} else {
					if len(layout.PhysicalBoard.RowOrColumnStagger)-1 < len(fingermap) {
						return fmt.Errorf("An error occurred whilst parsing the layout shape.\nFor column staggered layouts the number of entries for `rowOrColumnStagger`' must match the width of the layout.")
					}

					staggerAmount := layout.PhysicalBoard.RowOrColumnStagger[coordinate.Column]
					layoutKey.PhysicalCoord.Y = float32(coordinate.Row) + staggerAmount
					layoutKey.PhysicalCoord.X = float32(coordinate.Column)

				}

				angle := -(math.Pi / 180 * board.SplitAngle * (2*boolToF(float64(layoutKey.Finger) < 4.5) - 1))

				rotatedX :=
					layoutKey.PhysicalCoord.X*float32(math.Cos(angle)) -
						layoutKey.PhysicalCoord.Y*float32(math.Sin(angle))

				rotatedY :=
					layoutKey.PhysicalCoord.X*float32(math.Sin(angle)) +
						layoutKey.PhysicalCoord.Y*float32(math.Cos(angle))

				layoutKey.PhysicalCoord.X = rotatedX
				layoutKey.PhysicalCoord.Y = rotatedY

				layout.Board[layoutKeyIdx] = layoutKey
			}
		}
	}

	return nil
}

func addMagicDirectionals(layout *Layout, directionalMagicKeys map[BoardCoordinate]string, coordToKeyIdx map[BoardCoordinate][]KeyIndex) {
	// TODO: Implement
	// for finalCoordinate, output := range directionalMagicKeys {
	// 	finalKeyIdx := coordToKeyIdx[finalCoordinate][0]
	// 	finalHand := layout.Board[coordToKeyIdx[finalCoordinate][0]].IsLeftHand()
	// 	for initialKeyIdx, initialKey := range layout.Board {
	// 		if initialKey.IsLeftHand() != finalHand {
	// 			firstInput := string(layout.Keys[initialKeyIdx])

	// 			layout.Magic = append(layout.Magic, layoutMagicRule{
	// 				From: []Combo{{KeyIndex(initialKeyIdx)}, {KeyIndex(finalKeyIdx)}},
	// 				To:   firstInput + output,
	// 			})
	// 		}
	// 	}
	// }
}

func addMagic(source layoutFileMagic, layout *Layout, layer string, coordToKeyIdx map[BoardCoordinate][]KeyIndex) error {
	rules := []layoutMagicRule{}

	for _, sourceRule := range source.Rules {
		rules = append(rules, layoutMagicRule{
			From:  sourceRule.Input,
			To:    sourceRule.Output,
			Layer: layer,
		})
	}

	// Override any existing magic rules that have the same input
	for _, newRule := range rules {
		ruleExists := false
		for i, existingRule := range layout.Magic {
			if existingRule.From == newRule.From {
				layout.Magic[i] = newRule
				ruleExists = true
			}
		}
		if !ruleExists {
			layout.Magic = append(layout.Magic, newRule)
		}
	}

	// TODO: properly implement ignoring a magic key
	// for _, coordinateSlice := range source.magicKeys {
	// 	coordinate := BoardCoordinate{
	// 		Column: coordinateSlice[0],
	// 		Row:    coordinateSlice[1],
	// 	}

	// 	for _, keyIdx := range coordToKeyIdx[coordinate] {
	// 		layout.Keys[keyIdx] = EmptyChar
	// 	}
	// }

	return nil
}

func addCombos(layout *Layout, combos []layoutFileCombo, layer string, coordToKeyIdx map[BoardCoordinate][]KeyIndex) error {
	for _, jsonCombo := range combos {
		if len(jsonCombo.Inputs) > 0 { // We are using non repeat letters
			combos := []Combo{}

			for _, comboString := range jsonCombo.Inputs {
				combo := Combo{}

				for _, letter := range comboString {
					keyIdx, found := layout.CharToKey[(letter)]

					if !found {
						return fmt.Errorf("There was an error parsing a layout file.\nA combo input was not found: letter %s, producing `%s`", string(letter), jsonCombo.Output)
					}

					combo = append(combo, keyIdx)
				}

				combos = append(combos, combo)
			}

			layout.Combos = append(layout.Combos, comboSource{
				Inputs: combos,
				Output: jsonCombo.Output,
				Layer:  layer,
			})
		}
	}

	return nil
}

// Returns a layout based off parsed json data.
func LoadLayoutFromJSON(json LayoutFile, layoutName string) (Layout, error) {
	var layout Layout

	layout.Name = layoutName

	directionalMagicKeys := make(map[BoardCoordinate]string)
	lettersSeenSoFar := make(map[rune]struct{})
	// Some code relies on coordToKeyIdx[0] to be the tap key of the base layer (assuming it exists)
	// This is currently guaranteed and must not be broken in the future
	coordToKeyIdx := make(map[BoardCoordinate][]KeyIndex)

	// Processing the fingers
	err := addFingersToLayout(&layout, json.Layout.Fingers, json.Fingermap, &lettersSeenSoFar, directionalMagicKeys, &coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	// Processing the thumbs
	err = addThumbsToLayout(&layout, json.Layout.Thumbs, &lettersSeenSoFar, directionalMagicKeys, &coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	getCharToKey(&layout)

	// implementing the fingermap
	err = addFingerMap(&layout, json.Fingermap, coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	// impementing physical board shape
	err = addBoardShape(&layout, json.Fingermap, json.Board, json.Physical, coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	// Tetra: exact thumb positions
	if len(json.ThumbPhysical[0])+len(json.ThumbPhysical[1]) > 0 {
		thumbRow := len(json.Layout.Fingers)
		leftLen := len(strings.Fields(strings.TrimSpace(json.Layout.Thumbs[0])))
		for hand := range 2 {
			for x, xy := range json.ThumbPhysical[hand] {
				col := x
				if hand == 1 {
					col += leftLen
				}
				for _, idx := range coordToKeyIdx[BoardCoordinate{Column: col, Row: thumbRow}] {
					layout.Board[idx].PhysicalCoord = PhysicalCoordinate{X: xy[0], Y: xy[1]}
					if n := len(json.ThumbPhysical[hand]); n > 0 {
						mid := json.ThumbPhysical[hand][n/2]
						layout.Board[idx].ThumbHome = PhysicalCoordinate{X: mid[0], Y: mid[1]}
						layout.Board[idx].HasThumbHome = true
					}
				}
			}
		}
	}

	// Tetra: scissor y
	for i := range layout.Board {
		if json.ScissorRowPitch > 0 {
			layout.Board[i].ScissorY = float32(layout.Board[i].BoardCoord.Row) * json.ScissorRowPitch
		} else {
			layout.Board[i].ScissorY = layout.Board[i].PhysicalCoord.Y
		}
	}

	// Tetra: alt fingers. A token is "-" or one or more "finger@mm" joined by "+",
	// nearest first (older forms: "1" = shared key, "r2" = reach-over).
	for row, line := range json.AltFingermap {
		for x, tok := range strings.Fields(strings.TrimSpace(line)) {
			if tok == "-" || tok == "-1" {
				continue
			}
			for _, part := range strings.Split(tok, "+") {
				dist := float32(5)
				if strings.HasPrefix(part, "r") {
					dist = 17
					part = strings.TrimPrefix(part, "r")
				}
				if at := strings.Index(part, "@"); at >= 0 {
					d, err := strconv.ParseFloat(part[at+1:], 32)
					if err != nil {
						return Layout{}, fmt.Errorf("altFingermap: bad distance in %s:\n%s", part, line)
					}
					dist = float32(d)
					part = part[:at]
				}
				finger, err := strconv.Atoi(part)
				if err != nil {
					return Layout{}, fmt.Errorf("altFingermap: %s is not a valid finger:\n%s", part, line)
				}
				for _, idx := range coordToKeyIdx[BoardCoordinate{Column: x, Row: row}] {
					k := &layout.Board[idx]
					if finger == k.Finger {
						continue
					}
					k.AltFingers = append(k.AltFingers, finger)
					k.AltDist = append(k.AltDist, dist)
					if !k.HasAlt || dist < k.AltDist[0] {
						k.HasAlt = true
						k.AltFinger = finger
					}
				}
			}
		}
	}

	// implementing magic directionals
	addMagicDirectionals(&layout, directionalMagicKeys, coordToKeyIdx)

	// implementing magic
	err = addMagic(json.Magic, &layout, "", coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	// implementing combos
	err = addCombos(&layout, json.Combos, "", coordToKeyIdx)
	if err != nil {
		return Layout{}, err
	}

	// implementing layers

	// Tetra: each finger's home column is the column of its home-row key nearest the same
	// hand's middle finger (so the index's extra inner column is not its home column). A key
	// pressed by its own finger in that finger's home column is "in its own column": two such
	// keys are never a sideways stretch, whatever the row stagger (the stagger is built to
	// follow the hand). OwnFinger keeps the loaded finger, because Finger is switched to an
	// alt finger while fingerings are tried.
	{
		midX := map[bool]float32{}
		hasMid := map[bool]bool{}
		for _, k := range layout.Board {
			if k.BoardCoord.Row == 1 && (k.Finger == 2 || k.Finger == 7) {
				midX[k.Finger == 2] = k.PhysicalCoord.X
				hasMid[k.Finger == 2] = true
			}
		}
		homeCol := map[int]int{}
		bestD := map[int]float32{}
		for _, k := range layout.Board {
			f := k.Finger
			if k.BoardCoord.Row != 1 || k.IsThumb() || !hasMid[f < 5] {
				continue
			}
			dx := k.PhysicalCoord.X - midX[f < 5]
			if dx < 0 {
				dx = -dx
			}
			if d, ok := bestD[f]; !ok || dx < d {
				bestD[f] = dx
				homeCol[f] = k.BoardCoord.Column
			}
		}
		for i := range layout.Board {
			k := &layout.Board[i]
			k.OwnFinger = k.Finger
			if c, ok := homeCol[k.Finger]; ok && !k.IsThumb() && k.BoardCoord.Column == c {
				k.OwnCol = true
			}
		}
	}

	// Tetra: stacking share of each alt press, from where the key sits: its sideways offset from
	// its own column (the home-row key of the same column) toward the helper's column. A thumb
	// reaching up to a bottom-row key always counts as stacking (unless the own finger slides away).
	{
		homeAt := map[int]float32{}   // column -> home-row x
		homeOf := map[int][]float32{} // finger -> home-row xs
		for _, k := range layout.Board {
			if k.BoardCoord.Row == 1 && !k.IsThumb() {
				homeAt[k.BoardCoord.Column] = k.PhysicalCoord.X
				homeOf[k.Finger] = append(homeOf[k.Finger], k.PhysicalCoord.X)
			}
		}
		for i := range layout.Board {
			k := &layout.Board[i]
			k.AltStack = make([]float64, len(k.AltFingers))
			own, okOwn := homeAt[k.BoardCoord.Column]
			for j, f := range k.AltFingers {
				hs := homeOf[f]
				if f == 4 || f == 5 || !okOwn || len(hs) == 0 {
					k.AltStack[j] = 1
					continue
				}
				h := hs[0]
				for _, x := range hs[1:] {
					if abs32(x-k.PhysicalCoord.X) < abs32(h-k.PhysicalCoord.X) {
						h = x
					}
				}
				dir := float32(1)
				if h < own {
					dir = -1
				}
				off := float64((k.PhysicalCoord.X-own)*dir) * 19.05 // mm toward the helper
				t := 1 - off/StackClearMM
				if t < 0 {
					t = 0
				}
				if t > 1 {
					t = 1
				}
				k.AltStack[j] = t
			}
		}
	}

	// Tetra: how often each thumb is busy with its own keys (Space, Enter, Shift, Magic, a thumb
	// letter), as a share of all key presses
	{
		var share [2]float64
		for hand := 0; hand < 2; hand++ {
			for _, tok := range strings.Fields(json.Layout.Thumbs[hand]) {
				share[hand] += thumbKeyShare(tok)
			}
		}
		for i := range layout.Board {
			layout.Board[i].ThumbShare = share
		}
	}

	// Tetra splay: natural sideways drift of every finger at each key's row (u). The left hand's
	// pinky side is -x, the right hand's +x. Rows 0/1/2 = top/home/bottom; thumbs never drift.
	if len(json.FingerDriftMM) == 4 {
		for i := range layout.Board {
			k := &layout.Board[i]
			r := k.BoardCoord.Row
			if r < 0 || r > 2 {
				continue
			}
			up := float32(1 - r) // +1 one row up, -1 one row down
			for f := 0; f < 10; f++ {
				if f == 4 || f == 5 {
					continue
				}
				side := float32(-1) // toward the left hand's pinky = -x
				if f >= 5 {
					side = 1
				}
				k.DriftRow[f] = side * json.FingerDriftMM[m(f)] / 19.05 * up
			}
		}
	}

	return layout, nil
}

// Returns a layout based off a filepath to a json(c) file.
func LoadLayoutFromFile(path string) (Layout, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return Layout{}, err
	}

	var data LayoutFile
	if err := json.Unmarshal(jsonc.ToJSON(raw), &data); err != nil {
		return Layout{}, err
	}

	base := filepath.Base(path)
	return LoadLayoutFromJSON(data, strings.TrimSuffix(base, filepath.Ext(base)))
}

// This function is for debugging the ast
func printLayoutRows(node *layoutRowNode) string {
	var out strings.Builder

	var walk func(n *layoutRowNode, depth int)
	walk = func(n *layoutRowNode, depth int) {
		if n == nil {
			return
		}

		for range depth {
			out.WriteString("  ")
		}

		fmt.Fprintf(&out, "%v: [%v]", n.token.value, n.token.tokenType)
		out.WriteString("\n")

		for _, c := range n.children {
			walk(c, depth+1)
		}
	}

	walk(node, 0)
	return out.String()
}

// TODO: make it consider (tap holds) and <directional magic>
func swapLayoutChar(fingers *[]string, thumbs *[2]string, char1, char2 rune) {
	// looping through each part of each row
	for i := 0; i < len(*fingers)+len(*thumbs); i++ {
		parts := []string{}
		if i < len(*fingers) {
			parts = strings.Split((*fingers)[i], " ")
		} else {
			index := i - len(*fingers)
			parts = strings.Split((*thumbs)[index], " ")
		}

		for j, part := range parts {
			chars := []rune(part)
			if len(chars) == 1 {
				if parts[j] == string(char1) {
					parts[j] = string(char2)
				} else if parts[j] == string(char2) {
					parts[j] = string(char1)
				}
			}
		}

		if i < len(*fingers) {
			(*fingers)[i] = strings.Join(parts, " ")
		} else {
			index := i - len(*fingers)
			(*thumbs)[index] = strings.Join(parts, " ")
		}
	}
}

func SwapLayoutFileLetter(layoutName, swapString string) error {
	path := "data/layouts/" + layoutName + ".jsonc"
	raw, err := os.ReadFile(path)
	if err != nil {
		return err
	}

	var data LayoutFile
	if err := json.Unmarshal(jsonc.ToJSON(raw), &data); err != nil {
		return err
	}

	for _, swapSeq := range strings.Split(swapString, " ") {
		chars := []rune(swapSeq)
		for i := 0; i < len(chars)-1; i++ {
			swapLayoutChar(&data.Layout.Fingers, &data.Layout.Thumbs, chars[i], chars[i+1])
		}
	}

	writeData, err := json.MarshalIndent(data, "", "  ")
	if err != nil {
		return err
	}
	err = os.WriteFile(path, writeData, 0644)
	if err != nil {
		return err
	}

	return nil
}

func abs32(x float32) float32 {
	if x < 0 {
		return -x
	}
	return x
}

// Share of all key presses per key symbol, measured on iweb10m typed with Tetra's thumbs (Shift,
// Enter, Magic as repeat plus a few rules). Used only to estimate how busy a thumb is.
// T5 (20 Dec): measured again on the cleaned iweb10m text as T5 types it, Shift-stacked " ? : ! included
// (each one a Shift hold, unless it follows a capital or another stacked symbol); same method as before:
// presses of each key / all key presses.
// T5 (21 Dec): measured again with the pinky alt keys (" and ? have keys of their own, only : and ! stay
// on Shift) and Shift held through spaces (a capital or Shift symbol right after Shift + Space needs no
// new Shift press).
var keyPressShare = map[string]float64{"space": 0.1691, "$": 0.0060, "'": 0.0033, ",": 0.0087, "-": 0.0022, ".": 0.0094, "\"": 0.0014, "?": 0.0007, "@": 0.0184, "^": 0.0232, "a": 0.0624, "b": 0.0120, "c": 0.0227, "d": 0.0284, "e": 0.0899, "f": 0.0162, "g": 0.0172, "h": 0.0375, "i": 0.0568, "j": 0.0015, "k": 0.0057, "l": 0.0284, "m": 0.0191, "n": 0.0532, "o": 0.0595, "p": 0.0150, "q": 0.0008, "r": 0.0456, "s": 0.0467, "t": 0.0707, "u": 0.0237, "v": 0.0098, "w": 0.0157, "x": 0.0024, "y": 0.0161, "z": 0.0007}

func thumbKeyShare(tok string) float64 {
	if tok == "skip" || tok == "" {
		return 0
	}
	if v, ok := keyPressShare[strings.ToLower(tok)]; ok {
		return v
	}
	return 0.03 // a thumb-letter copy or another symbol: a typical letter's share
}
