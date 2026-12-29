// words — 400 texts of 2 000 lines of 10 words, counted by 4 threads.
//
// The main thread sends the number of each text on a queue of 16 places. A worker takes a number,
// builds that text by appending, splits it into lines and words and counts them in a map of its
// own; when the queue is closed it adds its map to the shared one, under a mutex.
#include <charconv>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <iostream>
#include <mutex>
#include <string>
#include <string_view>
#include <thread>
#include <unordered_map>
#include <vector>

// The standard library has no channel: a queue with a limit, a mutex and two conditions.
class Channel {
public:
    explicit Channel(size_t capacity) : capacity(capacity) {}

    void send(int v) {
        std::unique_lock<std::mutex> lock(m);
        notFull.wait(lock, [this] { return queue.size() < capacity; });
        queue.push_back(v);
        notEmpty.notify_one();
    }

    bool receive(int &v) {
        std::unique_lock<std::mutex> lock(m);
        notEmpty.wait(lock, [this] { return !queue.empty() || closed; });
        if (queue.empty()) {
            return false;
        }
        v = queue.front();
        queue.pop_front();
        notFull.notify_one();
        return true;
    }

    void close() {
        std::lock_guard<std::mutex> lock(m);
        closed = true;
        notEmpty.notify_all();
    }

private:
    std::mutex m;
    std::condition_variable notFull, notEmpty;
    std::deque<int> queue;
    size_t capacity;
    bool closed = false;
};

static std::string buildText(int index) {
    std::string text;
    int64_t x = index + 1;
    for (int line = 0; line < 2000; line++) {
        for (int w = 0; w < 10; w++) {
            x = x * 48271 % 2147483647;
            if (w > 0) {
                text += " ";
            }
            // the word is written in place: no temporary strings
            char word[24] = "w";
            text.append(word, std::to_chars(word + 1, word + sizeof word, x % 200000).ptr);
        }
        text += "\n";
    }
    return text;
}

// The words of `text` added to `counts`: lines and words are views of the text, nothing is
// copied but the key of a word the map does not have yet.
static void countText(const std::string &text, std::unordered_map<std::string, int> &counts) {
    const std::string_view whole = text;
    size_t lineStart = 0;
    while (lineStart <= whole.size()) {
        size_t lineEnd = whole.find('\n', lineStart);
        if (lineEnd == std::string_view::npos) {
            lineEnd = whole.size();
        }
        const std::string_view line = whole.substr(lineStart, lineEnd - lineStart);
        lineStart = lineEnd + 1;
        if (line.empty()) {
            continue;
        }
        size_t start = 0;
        while (start <= line.size()) {
            size_t end = line.find(' ', start);
            if (end == std::string_view::npos) {
                end = line.size();
            }
            counts[std::string(line.substr(start, end - start))]++;
            start = end + 1;
        }
    }
}

int main() {
    const int texts = 400;
    const int workers = 4;
    Channel jobs(16);
    std::mutex m;
    std::unordered_map<std::string, int> total;

    std::vector<std::thread> group;
    for (int t = 0; t < workers; t++) {
        group.emplace_back([&] {
            std::unordered_map<std::string, int> counts;
            int index;
            while (jobs.receive(index)) {
                countText(buildText(index), counts);
            }
            std::lock_guard<std::mutex> lock(m);
            for (const auto &e : counts) {
                total[e.first] += e.second;
            }
        });
    }
    for (int i = 0; i < texts; i++) {
        jobs.send(i);
    }
    jobs.close();
    for (std::thread &t : group) {
        t.join();
    }

    int64_t words = 0;
    int64_t squares = 0;
    for (const auto &e : total) {
        words += e.second;
        squares += static_cast<int64_t>(e.second) * e.second;
    }
    std::cout << "words texts=" << texts << " words=" << words << " distinct=" << total.size()
              << " squares=" << squares << "\n";
    return 0;
}
