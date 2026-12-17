## macOS

Apple M1 (Virtual), 3 cores, macOS-26.7.3-arm64-arm-64bit-Mach-O; 2026-12-17 16:13 UTC.
Median of 2 rounds of 5 runs; the medians of two rounds differ by 128.2% at most (margin 10.0%).

**Time (× C++)**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 0.94 s (4.2×) | 0.93 s (4.1×) | 0.23 s | 2.65 s (11.7×) | 4.15 s (18.3×) |
| map | 0.73 s (1.8×) | 0.67 s (1.6×) | 0.41 s | 0.54 s (1.3×) | 1.41 s (3.4×) |
| strings | 0.29 s (1.4×) | 0.29 s (1.4×) | 0.21 s | 0.39 s (1.9×) | 0.75 s (3.6×) |
| objects | 0.94 s (2.3×) | 0.92 s (2.2×) | 0.41 s | 0.46 s (1.1×) | 4.00 s (9.7×) |

**Peak memory**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 23 MB | 23 MB | 52 MB | 244 MB | 244 MB |
| map | 13 MB | 13 MB | 8 MB | 125 MB | 26 MB |
| strings | 63 MB | 63 MB | 64 MB | 197 MB | 168 MB |
| objects | 9 MB | 9 MB | 5 MB | 324 MB | 26 MB |

**Executable size**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ |
|---|---:|---:|---:|
| list | 117 KB | 116 KB | 36 KB |
| map | 148 KB | 147 KB | 38 KB |
| strings | 136 KB | 118 KB | 38 KB |
| objects | 93 KB | 92 KB | 35 KB |

| Language | Version | Options |
|---|---|---|
| Fly 0.23.0 | fly 0.23.0 | -O2 (every run-time check on) |
| Fly 0.22.0 | fly 0.22.0 | -O2 (every run-time check on) |
| C++ | Apple clang version 21.0.0 (clang-2100.1.1.101) | -O2 -std=c++17 |
| Java | openjdk version "21.0.13.1" 2026-11-17 LTS | javac; java with default options |
| Python | Python 3.13.17 | CPython, default options |

Every program printed the same line in every language:

- `list n=5000000 checksum=671401124`
- `map words=2000000 distinct=100000 squares=41998746`
- `strings bytes=13778402 lines=1000000 sum=500395200111`
- `objects depth=16 nodes=14985902`
