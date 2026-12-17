// objects — binary trees of small objects in boxes, released when they go out of scope: one tree of depth
// 17, one of depth 16 kept to the end, and many short-lived trees of depth 4, 6, … 16.

struct Node {
    left: Option<Box<Node>>,
    right: Option<Box<Node>>,
}

impl Node {
    fn new(depth: i32) -> Box<Node> {
        if depth > 0 {
            Box::new(Node { left: Some(Node::new(depth - 1)), right: Some(Node::new(depth - 1)) })
        } else {
            Box::new(Node { left: None, right: None })
        }
    }

    fn check(&self) -> i64 {
        match (&self.left, &self.right) {
            (Some(l), Some(r)) => 1 + l.check() + r.check(),
            _ => 1,
        }
    }
}

fn main() {
    let max_depth = 16;
    let mut total = Node::new(max_depth + 1).check();
    let long_lived = Node::new(max_depth);
    let mut d = 4;
    while d <= max_depth {
        let iterations = 1 << (max_depth - d + 4);
        for _ in 0..iterations {
            total += Node::new(d).check();
        }
        d += 2;
    }
    total += long_lived.check();
    println!("objects depth={} nodes={}", max_depth, total);
}
