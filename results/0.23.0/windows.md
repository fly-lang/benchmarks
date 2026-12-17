## Windows

INTEL(R) XEON(R) PLATINUM 8573C, 4 cores, Windows-2025Server-10.0.26100-SP0; 2026-12-17 16:36 UTC.
Shortest of 2 rounds of 5 runs; the shortest runs of two rounds differ by 6.8% at most (margin 10.0%). Memory: median.

**Time (× C++)**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 0.88 s (1.5×) | 0.88 s (1.5×) | 0.59 s | 2.82 s (4.8×) | 3.05 s (5.2×) |
| map | 0.38 s (1.4×) | 0.37 s (1.4×) | 0.26 s | 0.36 s (1.4×) | 0.87 s (3.3×) |
| strings | 0.32 s (1.6×) | 0.32 s (1.6×) | 0.20 s | 0.36 s (1.8×) | 0.69 s (3.4×) |
| objects | 0.81 s (1.2×) | 0.81 s (1.2×) | 0.68 s | 0.23 s (0.3×) | 3.18 s (4.7×) |

**Peak memory**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 37 MB | 37 MB | 32 MB | 240 MB | 237 MB |
| map | 16 MB | 16 MB | 11 MB | 112 MB | 20 MB |
| strings | 63 MB | 63 MB | 60 MB | 223 MB | 165 MB |
| objects | 12 MB | 12 MB | 11 MB | 195 MB | 23 MB |

**Executable size**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ |
|---|---:|---:|---:|
| list | 96 KB | 90 KB | 262 KB |
| map | 126 KB | 118 KB | 265 KB |
| strings | 109 KB | 102 KB | 268 KB |
| objects | 77 KB | 70 KB | 261 KB |

| Language | Version | Options |
|---|---|---|
| Fly 0.23.0 | fly 0.23.0 | -O2 (every run-time check on) |
| Fly 0.22.0 | fly 0.22.0 | -O2 (every run-time check on) |
| C++ | Microsoft (R) C/C++ Optimizing Compiler Version 19.52.37032 for x64 | /O2 /EHsc |
| Java | openjdk version "21.0.13.1" 2026-11-17 LTS | javac; java with default options |
| Python | Python 3.13.17 | CPython, default options |

Every program printed the same line in every language:

- `list n=5000000 checksum=671401124`
- `map words=2000000 distinct=100000 squares=41998746`
- `strings bytes=13778402 lines=1000000 sum=500395200111`
- `objects depth=16 nodes=14985902`
