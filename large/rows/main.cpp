// rows — the One Billion Row Challenge at 20 000 000 rows: a text file of lines
// `<station>;<temperature>` read by 4 threads, and for each station its lowest, mean and highest
// temperature, printed in the order of the names.
//
// The file is cut in 4 parts of the same size. A thread opens the file, moves to its part and
// reads the lines that start in it, keeping the figures of each station in a map of its own; at
// the end it adds them to the shared map, under a mutex. A temperature has one decimal: it is
// kept in tenths, as an integer, so every language computes the same mean.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <mutex>
#include <string>
#include <string_view>
#include <thread>
#include <unordered_map>
#include <vector>

struct Stats {
    int min;
    int max;
    int64_t sum;
    int count;
};

// "-12.3" is -123.
static int parseTenths(std::string_view text) {
    size_t i = 0;
    bool negative = false;
    if (text[i] == '-') {
        negative = true;
        i++;
    }
    int value = 0;
    for (; i < text.size(); i++) {
        if (text[i] != '.') {
            value = value * 10 + (text[i] - '0');
        }
    }
    return negative ? -value : value;
}

// The lines of a file, read through a buffer of 1 MiB: a line is a view of the buffer, found with
// memchr, and holds until the next one is asked. (std::getline copies each line, and in some
// libraries reads it one character at a time.)
class Lines {
public:
    Lines(const std::string &path, int64_t from) : buffer(1 << 20), in(path, std::ios::binary) {
        in.seekg(from);
    }

    // The next line without its '\n', and the bytes it took in the file; false at the end.
    bool next(std::string_view &line, int64_t &taken) {
        for (;;) {
            const char *start = buffer.data() + pos;
            const char *nl = static_cast<const char *>(std::memchr(start, '\n', len - pos));
            if (nl != nullptr) {
                line = std::string_view(start, static_cast<size_t>(nl - start));
                taken = static_cast<int64_t>(line.size()) + 1;
                pos += line.size() + 1;
                return true;
            }
            // no end of line in what is left: move it to the front and read more
            std::memmove(buffer.data(), start, len - pos);
            len -= pos;
            pos = 0;
            if (len == buffer.size() || !in) {
                break;
            }
            in.read(buffer.data() + len, static_cast<std::streamsize>(buffer.size() - len));
            const size_t got = static_cast<size_t>(in.gcount());
            if (got == 0) {
                break;
            }
            len += got;
        }
        if (len == 0) {
            return false;
        }
        // the last line of the file, without a '\n'
        line = std::string_view(buffer.data(), len);
        taken = static_cast<int64_t>(len);
        pos = len;
        return true;
    }

private:
    std::vector<char> buffer;
    std::ifstream in;
    size_t pos = 0;
    size_t len = 0;
};

// -123 is "-12.3".
static std::string formatTenths(int64_t tenths) {
    std::string sign;
    if (tenths < 0) {
        sign = "-";
        tenths = -tenths;
    }
    return sign + std::to_string(tenths / 10) + "." + std::to_string(tenths % 10);
}

// The lines of the file that start in [start, end), added to stats.
static void readPart(const std::string &path, int64_t start, int64_t end,
                     std::unordered_map<std::string, Stats> &stats) {
    Lines lines(path, start > 0 ? start - 1 : 0);
    int64_t pos = start;
    std::string_view line;
    int64_t taken = 0;
    if (start > 0) {
        // The line that holds the byte before start belongs to the part before.
        if (!lines.next(line, taken)) {
            return;
        }
        pos = start - 1 + taken;
    }
    std::string name;
    while (pos < end && lines.next(line, taken)) {
        pos += taken;
        const size_t semi = line.find(';');
        if (semi == std::string_view::npos) {
            continue;
        }
        name.assign(line.data(), semi);
        const int tenths = parseTenths(line.substr(semi + 1));
        auto it = stats.find(name);
        if (it != stats.end()) {
            Stats &s = it->second;
            s.min = std::min(s.min, tenths);
            s.max = std::max(s.max, tenths);
            s.sum += tenths;
            s.count++;
        } else {
            stats.emplace(name, Stats{tenths, tenths, tenths, 1});
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        return 1;
    }
    const std::string path = argv[1];
    const int workers = 4;
    std::ifstream whole(path, std::ios::binary | std::ios::ate);
    const int64_t size = whole.tellg();
    whole.close();
    std::mutex m;
    std::unordered_map<std::string, Stats> total;

    std::vector<std::thread> group;
    for (int t = 0; t < workers; t++) {
        const int64_t start = size * t / workers;
        const int64_t end = size * (t + 1) / workers;
        group.emplace_back([&, start, end] {
            std::unordered_map<std::string, Stats> stats;
            readPart(path, start, end, stats);
            std::lock_guard<std::mutex> lock(m);
            for (const auto &e : stats) {
                auto it = total.find(e.first);
                if (it != total.end()) {
                    Stats &s = it->second;
                    s.min = std::min(s.min, e.second.min);
                    s.max = std::max(s.max, e.second.max);
                    s.sum += e.second.sum;
                    s.count += e.second.count;
                } else {
                    total.emplace(e.first, e.second);
                }
            }
        });
    }
    for (std::thread &t : group) {
        t.join();
    }

    std::vector<std::string> names;
    for (const auto &e : total) {
        names.push_back(e.first);
    }
    std::sort(names.begin(), names.end());
    std::string out = "{";
    for (const std::string &name : names) {
        const Stats &s = total[name];
        // The mean, rounded to the nearest tenth, a half upwards: floor((2 sum + count) / (2 count)).
        int64_t twice = 2 * s.sum + s.count;
        int64_t mean = twice / (2 * s.count);
        if (twice < 0 && twice % (2 * s.count) != 0) {
            mean--;
        }
        if (out.size() > 1) {
            out += ", ";
        }
        out += name + "=" + formatTenths(s.min) + "/" + formatTenths(mean) + "/" + formatTenths(s.max);
    }
    out += "}";
    std::cout << out << "\n";
    return 0;
}
