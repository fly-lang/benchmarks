// map — 2 000 000 words counted in a Dictionary<String, Int>.

let n = 2_000_000
var counts: [String: Int] = [:]
var x = 42
for _ in 0..<n {
    x = x * 48271 % 2147483647
    counts["w\(x % 100000)", default: 0] += 1
}
var squares = 0
for v in counts.values {
    squares += v * v
}
print("map words=\(n) distinct=\(counts.count) squares=\(squares)")
