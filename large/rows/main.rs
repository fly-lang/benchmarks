// rows — the One Billion Row Challenge at 20 000 000 rows: a text file of lines
// `<station>;<temperature>` read by 4 threads, and for each station its lowest, mean and highest
// temperature, printed in the order of the names.
//
// The file is cut in 4 parts of the same size. A thread opens the file, moves to its part and
// reads the lines that start in it, keeping the figures of each station in a map of its own; at
// the end it adds them to the shared map, under a mutex. A temperature has one decimal: it is
// kept in tenths, as an integer, so every language computes the same mean.
use std::collections::HashMap;
use std::fs::File;
use std::io::{BufRead, BufReader, Seek, SeekFrom};
use std::sync::Mutex;
use std::thread;

struct Stats {
    min: i32,
    max: i32,
    sum: i64,
    count: i32,
}

// "-12.3" is -123.
fn parse_tenths(text: &str) -> i32 {
    let bytes = text.as_bytes();
    let mut i = 0;
    let mut negative = false;
    if bytes[0] == b'-' {
        negative = true;
        i = 1;
    }
    let mut value = 0;
    while i < bytes.len() {
        if bytes[i] != b'.' {
            value = value * 10 + (bytes[i] - b'0') as i32;
        }
        i += 1;
    }
    if negative {
        -value
    } else {
        value
    }
}

// -123 is "-12.3".
fn format_tenths(tenths: i64) -> String {
    let v = tenths.abs();
    format!("{}{}.{}", if tenths < 0 { "-" } else { "" }, v / 10, v % 10)
}

// The lines of the file that start in [start, end), added to stats.
fn read_part(path: &str, start: u64, end: u64, stats: &mut HashMap<String, Stats>) {
    let mut file = File::open(path).unwrap();
    let mut pos = start;
    let mut line = String::new();
    if start > 0 {
        file.seek(SeekFrom::Start(start - 1)).unwrap();
    }
    let mut reader = BufReader::with_capacity(1 << 20, file);
    if start > 0 {
        // The line that holds the byte before start belongs to the part before.
        pos = start - 1 + reader.read_line(&mut line).unwrap() as u64;
    }
    while pos < end {
        line.clear();
        let got = reader.read_line(&mut line).unwrap();
        if got == 0 {
            break;
        }
        pos += got as u64;
        let text = line.trim_end_matches('\n');
        let semi = text.find(';').unwrap();
        let name = &text[..semi];
        let tenths = parse_tenths(&text[semi + 1..]);
        match stats.get_mut(name) {
            Some(s) => {
                s.min = s.min.min(tenths);
                s.max = s.max.max(tenths);
                s.sum += tenths as i64;
                s.count += 1;
            }
            None => {
                stats.insert(name.to_string(), Stats { min: tenths, max: tenths, sum: tenths as i64, count: 1 });
            }
        }
    }
}

fn main() {
    let path = std::env::args().nth(1).unwrap();
    let workers: u64 = 4;
    let size = std::fs::metadata(&path).unwrap().len();
    let total: Mutex<HashMap<String, Stats>> = Mutex::new(HashMap::new());

    thread::scope(|scope| {
        for t in 0..workers {
            let start = size * t / workers;
            let end = size * (t + 1) / workers;
            let path = &path;
            let total = &total;
            scope.spawn(move || {
                let mut stats: HashMap<String, Stats> = HashMap::new();
                read_part(path, start, end, &mut stats);
                let mut total = total.lock().unwrap();
                for (name, part) in stats {
                    match total.get_mut(&name) {
                        Some(s) => {
                            s.min = s.min.min(part.min);
                            s.max = s.max.max(part.max);
                            s.sum += part.sum;
                            s.count += part.count;
                        }
                        None => {
                            total.insert(name, part);
                        }
                    }
                }
            });
        }
    });

    let total = total.into_inner().unwrap();
    let mut names: Vec<&String> = total.keys().collect();
    names.sort();
    let mut out = String::from("{");
    for name in names {
        let s = &total[name];
        // The mean, rounded to the nearest tenth, a half upwards: floor((2 sum + count) / (2 count)).
        let mean = (2 * s.sum + s.count as i64).div_euclid(2 * s.count as i64);
        if out.len() > 1 {
            out.push_str(", ");
        }
        out.push_str(&format!("{}={}/{}/{}", name, format_tenths(s.min as i64), format_tenths(mean),
                              format_tenths(s.max as i64)));
    }
    out.push('}');
    println!("{}", out);
}
