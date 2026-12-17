## Linux

AMD EPYC 9V45 96-Core Processor, 4 cores, Linux-7.0.0-1020-azure-x86_64-with-glibc2.43; 2026-12-17 16:11 UTC.
Median of 2 rounds of 5 runs; the medians of two rounds differ by 5.3% at most (margin 10.0%).

**Time (× C++)**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 0.52 s (1.6×) | 0.52 s (1.5×) | 0.33 s | 1.39 s (4.2×) | 2.73 s (8.2×) |
| map | 0.16 s (1.2×) | 0.16 s (1.2×) | 0.14 s | 0.18 s (1.3×) | 0.48 s (3.5×) |
| strings | 0.12 s (1.2×) | 0.12 s (1.2×) | 0.10 s | 0.22 s (2.3×) | 0.46 s (4.8×) |
| objects | 0.52 s (2.4×) | 0.52 s (2.4×) | 0.21 s | 0.14 s (0.6×) | 2.18 s (10.2×) |

**Peak memory**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 22 MB | 22 MB | 35 MB | 243 MB | 229 MB |
| map | 17 MB | 17 MB | 17 MB | 114 MB | 19 MB |
| strings | 62 MB | 62 MB | 56 MB | 215 MB | 160 MB |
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
