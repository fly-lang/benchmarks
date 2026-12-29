// list — 5 000 000 integers added to a vector, sorted, folded into a checksum.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    const int n = 5000000;
    std::vector<int> xs;
    xs.reserve(n);
    int64_t x = 42;
    for (int i = 0; i < n; i++) {
        x = x * 48271 % 2147483647;
        xs.push_back(static_cast<int>(x % 1000000));
    }
    std::sort(xs.begin(), xs.end());
    int64_t c = 0;
    for (int v : xs) {
        c = (c * 31 + v) % 1000000007;
    }
    std::cout << "list n=" << n << " checksum=" << c << "\n";
    return 0;
}
