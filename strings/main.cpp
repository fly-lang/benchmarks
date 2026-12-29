// strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
// each line parsed again.
#include <charconv>
#include <cstdint>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

int main() {
    const int n = 1000000;
    std::string text;
    int64_t x = 42;
    for (int i = 0; i < n; i++) {
        x = x * 48271 % 2147483647;
        // the digits are written in place: no temporary strings
        char digits[24];
        text.append(digits, std::to_chars(digits, digits + sizeof digits, i).ptr);
        text += ',';
        text.append(digits, std::to_chars(digits, digits + sizeof digits, x % 1000000).ptr);
        text += '\n';
    }
    // a line is a view of the text: nothing is copied
    const std::string_view whole = text;
    std::vector<std::string_view> lines;
    size_t start = 0;
    for (size_t end = whole.find('\n'); end != std::string_view::npos; end = whole.find('\n', start)) {
        lines.push_back(whole.substr(start, end - start));
        start = end + 1;
    }
    lines.push_back(whole.substr(start));
    int count = 0;
    int64_t sum = 0;
    for (const std::string_view line : lines) {
        if (line.empty()) {
            continue;
        }
        size_t comma = line.find(',');
        int64_t index = 0;
        std::from_chars(line.data(), line.data() + comma, index);
        if (index != count) {
            std::cerr << "line " << count << " reads " << index << "\n";
            return 1;
        }
        int64_t number = 0;
        std::from_chars(line.data() + comma + 1, line.data() + line.size(), number);
        sum += number;
        count++;
    }
    std::cout << "strings bytes=" << text.size() << " lines=" << count << " sum=" << sum << "\n";
    return 0;
}
