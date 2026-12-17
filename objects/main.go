// objects — binary trees of small objects (the garbage collector releases them): one tree of depth 17,
// one of depth 16 kept to the end, and many short-lived trees of depth 4, 6, … 16.
package main

import "fmt"

type Node struct {
	left, right *Node
}

func newNode(depth int) *Node {
	if depth > 0 {
		return &Node{newNode(depth - 1), newNode(depth - 1)}
	}
	return &Node{}
}

func (n *Node) check() int64 {
	if n.left == nil {
		return 1
	}
	return 1 + n.left.check() + n.right.check()
}

func main() {
	const maxDepth = 16
	total := newNode(maxDepth + 1).check()
	longLived := newNode(maxDepth)
	for d := 4; d <= maxDepth; d += 2 {
		iterations := 1 << (maxDepth - d + 4)
		for i := 0; i < iterations; i++ {
			total += newNode(d).check()
		}
	}
	total += longLived.check()
	fmt.Printf("objects depth=%d nodes=%d\n", maxDepth, total)
}
