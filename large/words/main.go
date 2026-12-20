// words — 400 texts of 2 000 lines of 10 words, counted by 4 goroutines.
//
// The main goroutine sends the number of each text on a channel of 16 places. A worker takes a
// number, builds that text by appending, splits it into lines and words and counts them in a map
// of its own; when the channel is closed it adds its map to the shared one, under a mutex.
package main

import (
	"fmt"
	"strconv"
	"strings"
	"sync"
)

func buildText(index int) string {
	var sb strings.Builder
	x := int64(index) + 1
	for line := 0; line < 2000; line++ {
		for w := 0; w < 10; w++ {
			x = x * 48271 % 2147483647
			if w > 0 {
				sb.WriteByte(' ')
			}
			sb.WriteByte('w')
			sb.WriteString(strconv.FormatInt(x%200000, 10))
		}
		sb.WriteByte('\n')
	}
	return sb.String()
}

func countText(text string, counts map[string]int) {
	for _, line := range strings.Split(text, "\n") {
		if line == "" {
			continue
		}
		for _, word := range strings.Split(line, " ") {
			counts[word]++
		}
	}
}

func main() {
	const texts = 400
	const workers = 4
	jobs := make(chan int, 16)
	var m sync.Mutex
	total := map[string]int{}

	var group sync.WaitGroup
	for t := 0; t < workers; t++ {
		group.Add(1)
		go func() {
			defer group.Done()
			counts := map[string]int{}
			for index := range jobs {
				countText(buildText(index), counts)
			}
			m.Lock()
			for word, n := range counts {
				total[word] += n
			}
			m.Unlock()
		}()
	}
	for i := 0; i < texts; i++ {
		jobs <- i
	}
	close(jobs)
	group.Wait()

	var words, squares int64
	for _, v := range total {
		words += int64(v)
		squares += int64(v) * int64(v)
	}
	fmt.Printf("words texts=%d words=%d distinct=%d squares=%d\n", texts, words, len(total), squares)
}
