# list — 5 000 000 integers added to a list, sorted, folded into a checksum.


def main():
    n = 5000000
    xs = []
    x = 42
    for _ in range(n):
        x = x * 48271 % 2147483647
        xs.append(x % 1000000)
    xs.sort()
    c = 0
    for v in xs:
        c = (c * 31 + v) % 1000000007
    print(f"list n={n} checksum={c}")


main()
