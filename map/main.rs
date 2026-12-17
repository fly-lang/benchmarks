// map — 2 000 000 words counted in a HashMap<String, i32>.
use std::collections::HashMap;

fn main() {
    let n = 2_000_000;
    let mut counts: HashMap<String, i32> = HashMap::new();
    let mut x: i64 = 42;
    for _ in 0..n {
        x = x * 48271 % 2147483647;
        *counts.entry(format!("w{}", x % 100000)).or_insert(0) += 1;
    }
    let squares: i64 = counts.values().map(|&v| v as i64 * v as i64).sum();
    println!("map words={} distinct={} squares={}", n, counts.len(), squares);
}
