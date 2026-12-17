// list — 5 000 000 integers added to an Array, sorted, folded into a checksum.

let n = 5_000_000
var xs: [Int] = []
var x = 42
for _ in 0..<n {
    x = x * 48271 % 2147483647
    xs.append(x % 1000000)
}
xs.sort()
var c = 0
for v in xs {
    c = (c * 31 + v) % 1000000007
}
print("list n=\(n) checksum=\(c)")
