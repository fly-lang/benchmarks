# objects — binary trees of small objects: one tree of depth 17, one of depth 16 kept to the end, and
# many short-lived trees of depth 4, 6, … 16.


class Node:
    __slots__ = ("left", "right")

    def __init__(self, depth):
        if depth > 0:
            self.left = Node(depth - 1)
            self.right = Node(depth - 1)
        else:
            self.left = None
            self.right = None

    def check(self):
        if self.left is None:
            return 1
        return 1 + self.left.check() + self.right.check()


def main():
    max_depth = 16
    total = Node(max_depth + 1).check()
    long_lived = Node(max_depth)
    for d in range(4, max_depth + 1, 2):
        iterations = 1 << (max_depth - d + 4)
        for _ in range(iterations):
            total += Node(d).check()
    total += long_lived.check()
    print(f"objects depth={max_depth} nodes={total}")


main()
