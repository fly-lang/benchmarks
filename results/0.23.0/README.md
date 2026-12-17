# Fly 0.23.0 benchmarks

The same four programs in Fly, the release before it, C++, Java and Python, on the GitHub runners of each system. The runners are shared machines: compare the columns of one table, not tables of different releases. Sources and method: [fly-lang/benchmarks](https://github.com/fly-lang/benchmarks).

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
