// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

int main() {
    const int n = 1000000;
    std::string text;
    int64_t x = 42;
    for (int i = 0; i < n; i++) {
        x = x * 48271 % 2147483647;
        text += std::to_string(i) + "," + std::to_string(x % 1000000) + "\n";
    }
    std::vector<std::string> lines;
    size_t start = 0;
    for (size_t end = text.find('\n'); end != std::string::npos; end = text.find('\n', start)) {
        lines.push_back(text.substr(start, end - start));
        start = end + 1;
    }
    lines.push_back(text.substr(start));
    int count = 0;
    int64_t sum = 0;
    for (const std::string &line : lines) {
        if (line.empty()) {
            continue;
        }
        size_t comma = line.find(',');
        int64_t index = std::stoll(line.substr(0, comma));
        if (index != count) {
            std::cerr << "line " << count << " reads " << index << "\n";
            return 1;
        }
        sum += std::stoll(line.substr(comma + 1));
        count++;
    }
    std::cout << "strings bytes=" << text.size() << " lines=" << count << " sum=" << sum << "\n";
    return 0;
}
