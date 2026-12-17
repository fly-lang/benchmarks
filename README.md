# Fly benchmarks

How fast [Fly](https://flylang.org) programs are, compared with the release of Fly before them, C++, Rust, Go,
Java and Python, and Swift on macOS; and how fast Fly runs the programs of the Benchmarks Game, to set beside
the results published for other languages. The tables are measured at each release of Fly, on Linux and
Windows, and published as a [release of this repository](https://github.com/fly-lang/benchmarks/releases), one per version of Fly:
`v0.24.0` holds the tables of Fly 0.24.0 in its notes and, to download, the table and the measures of each
system (`.md`, and `.json` with every run).

The numbers inform: no threshold blocks a release.

## Fly against other languages

| Program | What it does |
|---|---|
| [`list`](list) | 5 000 000 integers added to a list, sorted, folded into a checksum |
| [`map`](map) | 2 000 000 words counted in a hash map of strings |
| [`strings`](strings) | a text of 1 000 000 lines built by appending, split back into lines, each line parsed |
| [`objects`](objects) | binary trees of small objects created and released, about 15 000 000 nodes |

Each folder holds the same program in every language: `main.fly`, `main.cpp`, `main.rs`, `main.go`,
`main.swift`, `Main.java`, `main.py`.

- **Same input.** No program reads a file: each makes its data with the same generator,
  `x = x * 48271 % 2147483647` from `x = 42`, which gives the same numbers in every language without an
  overflow.
- **Same result.** Each program prints one line, and a measure counts only when every language prints the
  same line: a program that leaves work out is refused.
- **Same algorithm, written the usual way of each language**: Fly's `List`, `Map` and classes, the C++
  standard library, `Vec` and `HashMap` in Rust, slices and maps in Go, `Array` and `Dictionary` in Swift,
  `ArrayList` and `HashMap` in Java, `list` and `dict` in Python. Nothing is tuned by hand. Fly and C++
  release their objects with `delete`, Rust when a `Box` goes out of scope, Swift by reference counting; Go,
  Java and Python have a garbage collector.

## The Benchmarks Game, Fly only

[`game/`](game) holds the programs of
[The Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/) written
in Fly, one thread each, to compare with the times published there for other languages. Each runs at the
size of the published results, and its output must have a known SHA-256 ([`game/cases.json`](game/cases.json)):
that output was checked against the published results (the values of n-body, spectral-norm, fannkuch-redux,
k-nucleotide and regex-redux at full size; mandelbrot and fasta byte for byte against a reference at small
sizes).

| Program | Size | What it measures |
|---|---:|---|
| [`nbody`](game/nbody) | 50 000 000 | floating point: the orbits of the Jovian planets |
| [`spectralnorm`](game/spectralnorm) | 5 500 | floating point in nested loops |
| [`fannkuchredux`](game/fannkuchredux) | 12 | integers and arrays: permutations |
| [`mandelbrot`](game/mandelbrot) | 16 000 | floating point and bits, a 32 MB bitmap written out |
| [`fasta`](game/fasta) | 25 000 000 | a generator and 254 MB of text written out |
| [`knucleotide`](game/knucleotide) | fasta 25 000 000 | a hash table: the pieces of a DNA sequence read from standard input |
| [`regexredux`](game/regexredux) | fasta 5 000 000 | `fly.regex`: matches and replacements on 50 MB |

`pidigits` needs integers of any size and `reverse-complement` is left for later. The times published by
the Benchmarks Game come from its own machine: they are a guide, not a measure taken beside Fly's.

## Are We Fast Yet, Fly only

[`awfy/`](awfy) holds the benchmarks of [Are We Fast Yet](https://github.com/smarr/are-we-fast-yet), made
to compare compilers across languages, ported to Fly from their Java version with the same harness:
`awfy <Benchmark> <iterations> <inner-iterations>` times each iteration and checks its result against the
published one. The sizes are those of its configuration ([`awfy/cases.json`](awfy/cases.json)), 10
iterations; the table gives the median time of one. Sources and licenses: [`awfy/NOTICE.md`](awfy/NOTICE.md).

All fourteen: the micro benchmarks Bounce, List, Mandelbrot, NBody, Permute, Queens, Sieve, Storage and
Towers, and the macro benchmarks CD, DeltaBlue, Havlak, Json and Richards, with the support library they use
([`awfy/Vector.fly`](awfy/Vector.fly), [`awfy/RedBlackTree.fly`](awfy/RedBlackTree.fly)).

## How it is measured

| Language | Built and run with |
|---|---|
| Fly, Fly before | `fly -O2`, every run-time check on (index, overflow, null), as a program ships |
| C++ | `g++ -O2` on Linux, `clang++ -O2` on macOS, `cl /O2 /EHsc` on Windows |
| Rust | `rustc -O` (opt-level 2, which leaves out the overflow check) |
| Go | `go build` with its default options |
| Swift (macOS only) | `swiftc -O` (overflow checked) |
| Java | `javac`, then `java` with its default options (Temurin 21) |
| Python | CPython 3.13 |

[`run.py`](run.py) builds every program once, then runs them 2 rounds of 5 times (the Benchmarks Game:
2 rounds of 2), the languages in turn so
that a slow moment of the machine falls on all of them. A table gives:

- the **shortest time** of the whole process, start of the JVM or of the interpreter included, and how many
  times the C++ time it is: a shared machine can only add time to a run, so the shortest run is the one the
  machine disturbed least (every run is kept in the `.json`, with the median);
- the **median peak memory** of the process (resident set on Linux and macOS, working set on Windows);
- the **size of the executable** for the compiled languages: Fly, C++, Rust, Go, Swift;
- how far apart the shortest runs of the two rounds are: that is how much two measures on the same machine
  agree. The margin stated with it is 10%.

The machines are the GitHub runners (`ubuntu-latest`, `windows-latest`). macOS only when asked (the input
`macos` of the workflow): its runners are often queued for a long time, and the whole measure would wait for
them. There C++ is `clang++ -O2`, and Swift is measured too. The runners are shared,
and their speed changes from one run to the next: compare the columns of one table, not the tables of two
releases. Each table names the processor, the system, and the version and options of every compiler.

## Running it

The workflow [Benchmarks](.github/workflows/benchmarks.yml) is started by hand with the version to measure
(and, if wanted, the version to compare it with), or by the release workflow of
[fly-lang/fly](https://github.com/fly-lang/fly) once a release is published. It installs both versions with
the published installer and measures each suite on each system in a job of its own, side by side (about
25 minutes in all); then it publishes the release `v<version>`. Measured again, the release is replaced.

On a machine of your own, with Python 3, Fly and the compilers of the other languages installed:

```sh
python3 run.py --fly ~/.flylang/versions/0.24.0/bin/fly --previous ~/.flylang/versions/0.23.0/bin/fly
```

The tables go to `measured/`. `--suites core` or `--suites game` measures one part, `--languages` and
`--cases` take a part of the first, `--runs` and `--rounds` change
the count, `--check` exits with 3 when the rounds differ more than `--margin`.

## License

Apache License 2.0, like Fly.
