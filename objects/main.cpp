// objects — binary trees of small objects created with new and released with delete: one tree of depth
// 17, one of depth 16 kept to the end, and many short-lived trees of depth 4, 6, … 16.
#include <cstdint>
#include <iostream>

struct Node {
    Node *left = nullptr;
    Node *right = nullptr;

    explicit Node(int depth) {
        if (depth > 0) {
            left = new Node(depth - 1);
            right = new Node(depth - 1);
        }
    }

    ~Node() {
        delete left;
        delete right;
    }

    int64_t check() const {
        if (left == nullptr) {
            return 1;
        }
        return 1 + left->check() + right->check();
    }
};

int main() {
    const int maxDepth = 16;
    Node *stretch = new Node(maxDepth + 1);
    int64_t total = stretch->check();
    delete stretch;
    Node *longLived = new Node(maxDepth);
    for (int d = 4; d <= maxDepth; d += 2) {
        int iterations = 1 << (maxDepth - d + 4);
        for (int i = 0; i < iterations; i++) {
            Node *tree = new Node(d);
            total += tree->check();
            delete tree;
        }
    }
    total += longLived->check();
    delete longLived;
    std::cout << "objects depth=" << maxDepth << " nodes=" << total << "\n";
    return 0;
}
