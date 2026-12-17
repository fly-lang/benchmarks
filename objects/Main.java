// objects — binary trees of small objects (the garbage collector releases them): one tree of depth 17,
// one of depth 16 kept to the end, and many short-lived trees of depth 4, 6, … 16.
public class Main {
    static final class Node {
        final Node left;
        final Node right;

        Node(int depth) {
            if (depth > 0) {
                left = new Node(depth - 1);
                right = new Node(depth - 1);
            } else {
                left = null;
                right = null;
            }
        }

        long check() {
            if (left == null) {
                return 1;
            }
            return 1 + left.check() + right.check();
        }
    }

    public static void main(String[] args) {
        final int maxDepth = 16;
        long total = new Node(maxDepth + 1).check();
        Node longLived = new Node(maxDepth);
        for (int d = 4; d <= maxDepth; d += 2) {
            int iterations = 1 << (maxDepth - d + 4);
            for (int i = 0; i < iterations; i++) {
                total += new Node(d).check();
            }
        }
        total += longLived.check();
        System.out.println("objects depth=" + maxDepth + " nodes=" + total);
    }
}
