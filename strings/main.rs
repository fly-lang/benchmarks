// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
use std::fmt::Write;

fn main() {
    let n = 1_000_000;
    let mut text = String::new();
    let mut x: i64 = 42;
    for i in 0..n {
        x = x * 48271 % 2147483647;
        writeln!(text, "{},{}", i, x % 1000000).unwrap();
    }
    let lines: Vec<&str> = text.split('\n').collect();
    let mut count: i64 = 0;
    let mut sum: i64 = 0;
    for line in lines {
        if line.is_empty() {
            continue;
        }
        let comma = line.find(',').unwrap();
        let index: i64 = line[..comma].parse().unwrap();
        if index != count {
            eprintln!("line {} reads {}", count, index);
            std::process::exit(1);
        }
        sum += line[comma + 1..].parse::<i64>().unwrap();
        count += 1;
    }
    println!("strings bytes={} lines={} sum={}", text.len(), count, sum);
}
