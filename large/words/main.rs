// words — 400 texts of 2 000 lines of 10 words, counted by 4 threads.
//
// The main thread sends the number of each text on a channel of 16 places. A worker takes a
// number, builds that text by appending, splits it into lines and words and counts them in a map
// of its own; when the channel is closed it adds its map to the shared one, under a mutex.
use std::collections::HashMap;
use std::fmt::Write;
use std::sync::mpsc::sync_channel;
use std::sync::Mutex;
use std::thread;

fn build_text(index: i32) -> String {
    let mut text = String::new();
    let mut x: i64 = index as i64 + 1;
    for _ in 0..2000 {
        for w in 0..10 {
            x = x * 48271 % 2147483647;
            if w > 0 {
                text.push(' ');
            }
            write!(text, "w{}", x % 200000).unwrap();
        }
        text.push('\n');
    }
    text
}

fn count_text(text: &str, counts: &mut HashMap<String, i32>) {
    for line in text.split('\n') {
        if line.is_empty() {
            continue;
        }
        for word in line.split(' ') {
            *counts.entry(word.to_string()).or_insert(0) += 1;
        }
    }
}

fn main() {
    let texts = 400;
    let workers = 4;
    let (sender, receiver) = sync_channel::<i32>(16);
    // The receiving end of a channel belongs to one thread: the workers share it under a mutex.
    let jobs = Mutex::new(receiver);
    let total: Mutex<HashMap<String, i32>> = Mutex::new(HashMap::new());

    thread::scope(|s| {
        for _ in 0..workers {
            s.spawn(|| {
                let mut counts: HashMap<String, i32> = HashMap::new();
                loop {
                    let job = jobs.lock().unwrap().recv();
                    match job {
                        Ok(index) => count_text(&build_text(index), &mut counts),
                        Err(_) => break,
                    }
                }
                let mut total = total.lock().unwrap();
                for (word, n) in counts {
                    *total.entry(word).or_insert(0) += n;
                }
            });
        }
        for i in 0..texts {
            sender.send(i).unwrap();
        }
        drop(sender);
    });

    let total = total.into_inner().unwrap();
    let words: i64 = total.values().map(|&v| v as i64).sum();
    let squares: i64 = total.values().map(|&v| v as i64 * v as i64).sum();
    println!("words texts={} words={} distinct={} squares={}", texts, words, total.len(), squares);
}
