// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"
)

func main() {
	const n = 1000000
	var sb strings.Builder
	x := int64(42)
	for i := 0; i < n; i++ {
		x = x * 48271 % 2147483647
		sb.WriteString(strconv.Itoa(i))
		sb.WriteByte(',')
		sb.WriteString(strconv.FormatInt(x%1000000, 10))
		sb.WriteByte('\n')
	}
	text := sb.String()
	count := 0
	var sum int64
	for _, line := range strings.Split(text, "\n") {
		if line == "" {
			continue
		}
		comma := strings.IndexByte(line, ',')
		index, _ := strconv.ParseInt(line[:comma], 10, 64)
		if index != int64(count) {
			fmt.Fprintf(os.Stderr, "line %d reads %d\n", count, index)
			os.Exit(1)
		}
		v, _ := strconv.ParseInt(line[comma+1:], 10, 64)
		sum += v
		count++
	}
	fmt.Printf("strings bytes=%d lines=%d sum=%d\n", len(text), count, sum)
}
