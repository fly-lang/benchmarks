// list — 5 000 000 integers added to a slice, sorted, folded into a checksum.
package main

import (
	"fmt"
	"slices"
)

func main() {
	const n = 5000000
	var xs []int
	x := int64(42)
	for i := 0; i < n; i++ {
		x = x * 48271 % 2147483647
		xs = append(xs, int(x%1000000))
	}
	slices.Sort(xs)
	var c int64
	for _, v := range xs {
		c = (c*31 + int64(v)) % 1000000007
	}
	fmt.Printf("list n=%d checksum=%d\n", n, c)
}
