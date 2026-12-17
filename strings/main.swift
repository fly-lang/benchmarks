// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
import Foundation

let n = 1_000_000
var text = ""
var x = 42
for i in 0..<n {
    x = x * 48271 % 2147483647
    text += "\(i),\(x % 1000000)\n"
}
var count = 0
var sum = 0
for line in text.split(separator: "\n", omittingEmptySubsequences: false) {
    if line.isEmpty {
        continue
    }
    let comma = line.firstIndex(of: ",")!
    let index = Int(line[..<comma])!
    if index != count {
        print("line \(count) reads \(index)")
        exit(1)
    }
    sum += Int(line[line.index(after: comma)...])!
    count += 1
}
print("strings bytes=\(text.utf8.count) lines=\(count) sum=\(sum)")
