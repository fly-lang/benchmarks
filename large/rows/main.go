// rows — the One Billion Row Challenge at 20 000 000 rows: a text file of lines
// `<station>;<temperature>` read by 4 goroutines, and for each station its lowest, mean and
// highest temperature, printed in the order of the names.
//
// The file is cut in 4 parts of the same size. A goroutine opens the file, moves to its part and
// reads the lines that start in it, keeping the figures of each station in a map of its own; at
// the end it adds them to the shared map, under a mutex. A temperature has one decimal: it is
// kept in tenths, as an integer, so every language computes the same mean.
package main

import (
	"bufio"
	"fmt"
	"io"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync"
)

type Stats struct {
	min   int
	max   int
	sum   int64
	count int
}

// "-12.3" is -123.
func parseTenths(text string) int {
	i := 0
	negative := false
	if text[0] == '-' {
		negative = true
		i = 1
	}
	value := 0
	for ; i < len(text); i++ {
		if text[i] != '.' {
			value = value*10 + int(text[i]-'0')
		}
	}
	if negative {
		return -value
	}
	return value
}

// -123 is "-12.3".
func formatTenths(tenths int64) string {
	sign := ""
	if tenths < 0 {
		sign = "-"
		tenths = -tenths
	}
	return sign + strconv.FormatInt(tenths/10, 10) + "." + strconv.FormatInt(tenths%10, 10)
}

// The lines of the file that start in [start, end), added to stats.
func readPart(path string, start, end int64, stats map[string]*Stats) {
	file, err := os.Open(path)
	if err != nil {
		panic(err)
	}
	defer file.Close()
	pos := start
	if start > 0 {
		file.Seek(start-1, io.SeekStart)
	}
	reader := bufio.NewReaderSize(file, 1<<20)
	if start > 0 {
		// The line that holds the byte before start belongs to the part before.
		line, _ := reader.ReadString('\n')
		pos = start - 1 + int64(len(line))
	}
	for pos < end {
		line, err := reader.ReadString('\n')
		if len(line) == 0 && err != nil {
			break
		}
		pos += int64(len(line))
		line = strings.TrimSuffix(line, "\n")
		semi := strings.IndexByte(line, ';')
		name := line[:semi]
		tenths := parseTenths(line[semi+1:])
		s := stats[name]
		if s != nil {
			if tenths < s.min {
				s.min = tenths
			}
			if tenths > s.max {
				s.max = tenths
			}
			s.sum += int64(tenths)
			s.count++
		} else {
			stats[name] = &Stats{tenths, tenths, int64(tenths), 1}
		}
	}
}

func main() {
	path := os.Args[1]
	const workers = 4
	info, err := os.Stat(path)
	if err != nil {
		panic(err)
	}
	size := info.Size()
	var m sync.Mutex
	total := map[string]*Stats{}

	var group sync.WaitGroup
	for t := int64(0); t < workers; t++ {
		start := size * t / workers
		end := size * (t + 1) / workers
		group.Add(1)
		go func() {
			defer group.Done()
			stats := map[string]*Stats{}
			readPart(path, start, end, stats)
			m.Lock()
			for name, part := range stats {
				s := total[name]
				if s != nil {
					if part.min < s.min {
						s.min = part.min
					}
					if part.max > s.max {
						s.max = part.max
					}
					s.sum += part.sum
					s.count += part.count
				} else {
					total[name] = part
				}
			}
			m.Unlock()
		}()
	}
	group.Wait()

	names := make([]string, 0, len(total))
	for name := range total {
		names = append(names, name)
	}
	sort.Strings(names)
	var out strings.Builder
	out.WriteByte('{')
	for i, name := range names {
		s := total[name]
		// The mean, rounded to the nearest tenth, a half upwards: floor((2 sum + count) / (2 count)).
		twice := 2*s.sum + int64(s.count)
		mean := twice / (2 * int64(s.count))
		if twice < 0 && twice%(2*int64(s.count)) != 0 {
			mean--
		}
		if i > 0 {
			out.WriteString(", ")
		}
		out.WriteString(name + "=" + formatTenths(int64(s.min)) + "/" + formatTenths(mean) + "/" +
			formatTenths(int64(s.max)))
	}
	out.WriteByte('}')
	fmt.Println(out.String())
}
