// map — 2 000 000 words counted in a map[string]int.
package main

import (
	"fmt"
	"strconv"
)

func main() {
	const n = 2000000
	counts := map[string]int{}
	x := int64(42)
	for i := 0; i < n; i++ {
		x = x * 48271 % 2147483647
		word := "w" + strconv.FormatInt(x%100000, 10)
		counts[word]++
	}
	var squares int64
	for _, v := range counts {
		squares += int64(v) * int64(v)
	}
	fmt.Printf("map words=%d distinct=%d squares=%d\n", n, len(counts), squares)
}
