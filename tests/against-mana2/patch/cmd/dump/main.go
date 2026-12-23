package main

import (
	"encoding/binary"
	"fmt"
	"os"

	"codeberg.org/zakkkk/mana2/core"
	_ "codeberg.org/zakkkk/mana2/stats"
)

func main() {
	l, err := core.LoadLayoutFromFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	f, _ := os.Create(os.Args[2])
	fmt.Println(string(l.Keys))
	w := func(ids []string, t [][]float64) {
		for i, id := range ids {
			fmt.Println(id, len(t[i]))
			binary.Write(f, binary.LittleEndian, t[i])
		}
	}
	a, b, c, d := []string{}, []string{}, []string{}, []string{}
	for _, s := range core.StatsDefns.MonogramStats {
		a = append(a, s.Id)
	}
	for _, s := range core.StatsDefns.BigramStats {
		b = append(b, s.Id)
	}
	for _, s := range core.StatsDefns.SkipgramStats {
		c = append(c, s.Id)
	}
	for _, s := range core.StatsDefns.TrigramStats {
		d = append(d, s.Id)
	}
	w(a, l.GetMonogramStatsArray())
	w(b, l.GetBigramStatsArray())
	w(c, l.GetSkipgramStatsArray())
	w(d, l.GetTrigramStatsArray())
	f.Close()
}
