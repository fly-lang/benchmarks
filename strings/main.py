# strings — a text of 1 000 000 lines "<index>,<number>" built by appending, split back into lines,
# each line parsed again.


def main():
    n = 1000000
    parts = []
    x = 42
    for i in range(n):
        x = x * 48271 % 2147483647
        parts.append(f"{i},{x % 1000000}\n")
    text = "".join(parts)
    count = 0
    total = 0
    for line in text.split("\n"):
        if not line:
            continue
        comma = line.index(",")
        index = int(line[:comma])
        if index != count:
            raise SystemExit(f"line {count} reads {index}")
        total += int(line[comma + 1:])
        count += 1
    print(f"strings bytes={len(text)} lines={count} sum={total}")


main()
