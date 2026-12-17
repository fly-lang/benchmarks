## Linux

INTEL(R) XEON(R) PLATINUM 8573C, 4 cores, Linux-7.0.0-1020-azure-x86_64-with-glibc2.43; 2026-12-17 16:34 UTC.
Shortest of 2 rounds of 5 runs; the shortest runs of two rounds differ by 5.2% at most (margin 10.0%). Memory: median.

**Time (× C++)**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 0.84 s (1.8×) | 0.85 s (1.8×) | 0.47 s | 2.23 s (4.8×) | 3.07 s (6.6×) |
| map | 0.30 s (1.0×) | 0.30 s (1.0×) | 0.29 s | 0.31 s (1.1×) | 0.90 s (3.1×) |
| strings | 0.17 s (1.2×) | 0.17 s (1.1×) | 0.15 s | 0.32 s (2.2×) | 0.76 s (5.2×) |
| objects | 0.78 s (2.0×) | 0.77 s (2.0×) | 0.39 s | 0.21 s (0.5×) | 3.26 s (8.3×) |

**Peak memory**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 22 MB | 22 MB | 35 MB | 241 MB | 229 MB |
| map | 17 MB | 17 MB | 17 MB | 114 MB | 19 MB |
| strings | 62 MB | 62 MB | 56 MB | 219 MB | 160 MB |
| objects | 17 MB | 17 MB | 17 MB | 194 MB | 21 MB |

**Executable size**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ |
|---|---:|---:|---:|
| list | 83 KB | 74 KB | 17 KB |
| map | 118 KB | 109 KB | 18 KB |
| strings | 96 KB | 87 KB | 26 KB |
| objects | 60 KB | 51 KB | 24 KB |

| Language | Version | Options |
|---|---|---|
| Fly 0.23.0 | fly 0.23.0 | -O2 (every run-time check on) |
| Fly 0.22.0 | fly 0.22.0 | -O2 (every run-time check on) |
| C++ | g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0 | -O2 -std=c++17 |
| Java | openjdk version "21.0.13.1" 2026-11-17 LTS | javac; java with default options |
| Python | Python 3.13.18 | CPython, default options |

Every program printed the same line in every language:

- `list n=5000000 checksum=671401124`
- `map words=2000000 distinct=100000 squares=41998746`
- `strings bytes=13778402 lines=1000000 sum=500395200111`
- `objects depth=16 nodes=14985902`
