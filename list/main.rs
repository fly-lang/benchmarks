// list — 5 000 000 integers added to a Vec, sorted, folded into a checksum.

fn main() {
    let n = 5_000_000;
    let mut xs: Vec<i32> = Vec::new();
    let mut x: i64 = 42;
    for _ in 0..n {
        x = x * 48271 % 2147483647;
        xs.push((x % 1000000) as i32);
    }
    xs.sort_unstable();
    let mut c: i64 = 0;
    for &v in &xs {
        c = (c * 31 + v as i64) % 1000000007;
    }
    println!("list n={} checksum={}", n, c);
}
