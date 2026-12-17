# map — 2 000 000 words counted in a dict.


def main():
    n = 2000000
    counts = {}
    x = 42
    for _ in range(n):
        x = x * 48271 % 2147483647
        word = f"w{x % 100000}"
        counts[word] = counts.get(word, 0) + 1
    squares = 0
    for v in counts.values():
        squares += v * v
    print(f"map words={n} distinct={len(counts)} squares={squares}")


main()
