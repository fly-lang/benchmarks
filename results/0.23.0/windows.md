## Windows

AMD EPYC 9V45 96-Core Processor, 4 cores, Windows-2025Server-10.0.26100-SP0; 2026-12-17 16:13 UTC.
Median of 2 rounds of 5 runs; the medians of two rounds differ by 23.8% at most (margin 10.0%).

**Time (× C++)**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 0.57 s (1.4×) | 0.58 s (1.5×) | 0.40 s | 1.74 s (4.4×) | 3.00 s (7.5×) |
| map | 0.33 s (2.0×) | 0.37 s (2.2×) | 0.16 s | 0.30 s (1.8×) | 0.61 s (3.8×) |
| strings | 0.26 s (1.9×) | 0.26 s (1.9×) | 0.14 s | 0.24 s (1.7×) | 0.47 s (3.5×) |
| objects | 0.71 s (1.5×) | 0.69 s (1.4×) | 0.49 s | 0.13 s (0.3×) | 2.23 s (4.6×) |

**Peak memory**

| Program | Fly 0.23.0 | Fly 0.22.0 | C++ | Java | Python |
|---|---:|---:|---:|---:|---:|
| list | 37 MB | 37 MB | 32 MB | 241 MB | 237 MB |
| map | 16 MB | 16 MB | 11 MB | 114 MB | 20 MB |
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
