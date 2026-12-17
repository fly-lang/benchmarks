// objects — binary trees of small objects, released by reference counting: one tree of depth 17, one of
// depth 16 kept to the end, and many short-lived trees of depth 4, 6, … 16.

final class Node {
    let left: Node?
    let right: Node?

    init(_ depth: Int) {
        if depth > 0 {
            left = Node(depth - 1)
            right = Node(depth - 1)
        } else {
            left = nil
            right = nil
        }
    }

    func check() -> Int {
        guard let l = left, let r = right else {
            return 1
        }
        return 1 + l.check() + r.check()
    }
}

let maxDepth = 16
var total = Node(maxDepth + 1).check()
let longLived = Node(maxDepth)
var d = 4
while d <= maxDepth {
    let iterations = 1 << (maxDepth - d + 4)
    for _ in 0..<iterations {
        total += Node(d).check()
    }
    d += 2
}
total += longLived.check()
print("objects depth=\(maxDepth) nodes=\(total)")
