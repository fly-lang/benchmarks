// map — 2 000 000 words counted in an unordered_map.
#include <charconv>
#include <cstdint>
#include <iostream>
#include <string>
#include <unordered_map>

int main() {
    const int n = 2000000;
    std::unordered_map<std::string, int> counts;
    int64_t x = 42;
    for (int i = 0; i < n; i++) {
        x = x * 48271 % 2147483647;
        // the word is written in place: no temporary strings
        char word[24] = "w";
        const char *end = std::to_chars(word + 1, word + sizeof word, x % 100000).ptr;
        counts[std::string(word, static_cast<size_t>(end - word))]++;
    }
    int64_t squares = 0;
    for (const auto &e : counts) {
        squares += static_cast<int64_t>(e.second) * e.second;
    }
    std::cout << "map words=" << n << " distinct=" << counts.size() << " squares=" << squares << "\n";
    return 0;
}
