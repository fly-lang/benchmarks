# Fly benchmarks

How fast [Fly](https://flylang.org) programs are, in five suites:

- **Fly against other languages**: four programs of this repository, the same in Fly, C++, Rust, Go, Java and
  Python, and Swift on macOS;
- **larger programs**: programs that do several things at once, the same in Fly, C, C++, Rust, Go and Java;
- **Fly on its own sources**: the compiler building the whole of Fly and running its suites, compared from
  one version of Fly to the next;
- **the Benchmarks Game**: its programs written in Fly, beside the C, C++, Rust and Java programs of the Benchmarks Game,
  measured on the same machine, and set against the times published by the Benchmarks Game;
- **Are We Fast Yet**: its fourteen benchmarks ported to Fly, beside its Java version on the same machine, and
  set against the factors over Java it published.

The tables are measured for each release of Fly, on Linux and Windows, and published as a
[release of this repository](https://github.com/fly-lang/benchmarks/releases), one per version of Fly:
`v0.24.0` holds the tables of Fly 0.24.0 in its notes and, to download, the tables and the measures of each
system (`.md`, and `.json` with every run). The numbers inform: no threshold blocks a release.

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

## Larger programs

The programs above are one loop or one data structure each, on one thread. [`large/`](large) holds programs
that do several things at once, each in Fly, C, C++, Rust, Go and Java (`main.fly`, `main.c`, `main.cpp`, `main.rs`,
`main.go`, `Main.java`), under the same three rules: same input, same line printed, the usual way of each
language with nothing but its standard library.

| Program | What it does |
|---|---|
| [`words`](large/words) | 400 texts of 2 000 lines counted by 4 threads: a channel hands out the texts, each thread builds its text, splits it and counts 8 000 000 words in a map of its own, then adds it to the shared map under a mutex |
| [`rows`](large/rows) | the [One Billion Row Challenge](https://github.com/gunnarmorling/1brc) at 20 000 000 rows: a text file of 345 MB of lines `<station>;<temperature>` read by 4 threads, each through a buffer from its quarter of the file, and the lowest, mean and highest temperature of each of 413 stations printed in the order of the names |

Each uses what its language gives for threads: `fly.sync` (`Group`, `Channel`, `Mutex`) in Fly, goroutines
and a channel in Go, `thread::scope` and `sync_channel` in Rust, `Thread` and `ArrayBlockingQueue` in Java;
C++ has threads but no channel, so its program holds a queue of twenty lines with a mutex and two
conditions. The time is the one of the clock, with every core of the machine free to work.

`rows` is the one program that reads a file: [`run.py`](run.py) writes it once, with the generator of the
other programs. The challenge asks for the mean rounded to one decimal: the programs keep a temperature in
tenths, as an integer, so that no rounding of a floating-point sum can make two languages print different
lines. They are written here, the plain way, for 4 threads: the fastest published entries of the challenge
map the file in memory and parse it by hand with vector instructions, which is not how a program is
usually written.

## Fly on its own sources

The largest programs written in Fly are Fly's own: compiler, standard library and tools, about 150 000
lines. As the Rust and Go projects do with theirs, they are measured against themselves, from one version
to the next; no other language stands beside them.

| Program | What it does |
|---|---|
| Fly builds Fly | the measured `fly` runs `fly build --profile dist` on the sources of Fly at its own commit: runtime, standard library, compiler, `fly`, `fly-lsp`, `fly-registry`, optimized and linked (stage 2 of Fly's bootstrap) |
| The suites of the compiler | the compiler just built compiles its own suites, the conformance suites and the driver's, with the sources of the compiler, and runs them (`ci/*/test_compiler` of fly-lang/fly) |

Both use every core, and much of the first is LLVM optimizing and linking. The table gives the shortest of
2 runs and, on Linux and macOS, the peak memory of the largest process. `run.py --suites self --fly-source
<dir>` needs a checkout of [fly-lang/fly](https://github.com/fly-lang/fly) at the commit of the measured
`fly`, after its stage 0 (`ci/linux/stage0.sh`, `ci/windows/stage0.ps1`), which fetches LLVM.

## The Benchmarks Game

[`game/`](game) holds the programs of
[The Computer Language Benchmarks Game](https://benchmarksgame-team.pages.debian.net/benchmarksgame/) written
in Fly, one thread each, at the sizes of the published results. Each output must have a known SHA-256
([`game/cases.json`](game/cases.json)); those outputs were checked against the published results.

| Program | Size | What it measures |
|---|---:|---|
| [`nbody`](game/nbody) | 50 000 000 | floating point: the orbits of the Jovian planets |
| [`spectralnorm`](game/spectralnorm) | 5 500 | floating point in nested loops |
| [`fannkuchredux`](game/fannkuchredux) | 12 | integers and arrays: permutations |
| [`mandelbrot`](game/mandelbrot) | 16 000 | floating point and bits, a 32 MB bitmap written out |
| [`fasta`](game/fasta) | 25 000 000 | a generator and 254 MB of text written out |
| [`knucleotide`](game/knucleotide) | fasta 25 000 000 | a hash table: the pieces of a DNA sequence read from standard input |
| [`regexredux`](game/regexredux) | fasta 5 000 000 | `fly.regex`: matches and replacements on 50 MB |

Beside each, on Linux, run the C, the C++, the Rust and the Java program of the Benchmarks Game (`game/*/ref/`, copied
unchanged, [license](game/LICENSE-benchmarksgame.md)), chosen by one rule: the fastest program of the language
that ran on one core there and needs nothing but the standard library; where there is none, the fastest one
that needs nothing else, and it is compared by its CPU time. Four exceptions, as published: regex-redux in C
uses PCRE2, in C++ Boost.Regex (the only C++ program measured there) and in Rust the crate `regex`, k-nucleotide in C uses `khash.h` from
klib ([`game/include`](game/include)). Every program, Fly's
too, is bound to one core with `taskset`. C, C++ and Rust are built with the published options (gcc and g++ `-O3 -march=ivybridge`, rustc `opt-level=3`,
`target-cpu=ivybridge`);
Java runs on the JVM (the published times are of GraalVM native images).

The C program measures the machine: its published CPU time divided by its time here says how much slower the
Benchmarks Game's machine (an Intel i5-3330 of 2012) is than the runner, and Fly's time times that factor
estimates Fly on that machine, beside every published result.

`pidigits` needs integers of any size and `reverse-complement` is left for later.

## Are We Fast Yet

[`awfy/`](awfy) holds the benchmarks of [Are We Fast Yet](https://github.com/smarr/are-we-fast-yet), made
to compare compilers across languages, ported to Fly from their Java version with the same harness:
`awfy <Benchmark> <iterations> <inner-iterations>` times each iteration and checks its result against the
published one. The sizes are those of its configuration ([`awfy/cases.json`](awfy/cases.json)); the table
gives the median time of one of 10 iterations. Sources and licenses: [`awfy/NOTICE.md`](awfy/NOTICE.md).

All fourteen: the micro benchmarks Bounce, List, Mandelbrot, NBody, Permute, Queens, Sieve, Storage and
Towers, and the macro benchmarks CD, DeltaBlue, Havlak, Json and Richards, with the support library they use
([`awfy/Vector.fly`](awfy/Vector.fly), [`awfy/RedBlackTree.fly`](awfy/RedBlackTree.fly)).

Beside Fly runs the Java version of Are We Fast Yet ([`awfy/java`](awfy/java), copied unchanged from a fixed
commit) by its own harness, 100 iterations of which the second half counts: the published results are taken
at peak performance, after warmup. Fly ÷ Java is then set beside the factors over Java that Are We Fast Yet
published ([`awfy/published.json`](awfy/published.json): Crystal, Node.js, Ruby and others, 2016).

## How it is measured

| Language | Built and run with |
|---|---|
| Fly | `fly -O2`, every run-time check on (index, overflow, null), as a program ships |
| C++ | `g++ -O2 -pthread` on Linux, `clang++ -O2 -pthread` on macOS, `cl /O2 /EHsc` on Windows |
| C (Benchmarks Game) | the published make line: gcc `-pipe -Wall -O3 -fomit-frame-pointer -march=ivybridge` |
| C++ (Benchmarks Game) | the published make line: g++ `-pipe -O3 -fomit-frame-pointer -march=ivybridge` |
| Rust (Benchmarks Game) | the published options: `rustc -C opt-level=3 -C target-cpu=ivybridge -C codegen-units=1` |
| Rust | `rustc -O` (opt-level 2, which leaves out the overflow check) |
| Go | `go build` with its default options |
| Swift (macOS only) | `swiftc -O` (overflow checked) |
| Java | `javac`, then `java` with its default options (Temurin 21) |
| Python | CPython 3.13 |

[`run.py`](run.py) builds every program once, then runs them 2 rounds of 5 times (the Benchmarks Game:
2 rounds of 2), the languages in turn so that a slow moment of the machine falls on all of them. A table gives:

- the **shortest time** of the whole process, start of the JVM or of the interpreter included, and how many
  times the C++ time it is: a shared machine can only add time to a run, so the shortest run is the one the
  machine disturbed least (every run is kept in the `.json`, with the median);
- the **median peak memory** of the process (resident set on Linux and macOS, working set on Windows);
- the **size of the executable** for the compiled languages: Fly, C++, Rust, Go, Swift;
- how far apart the shortest runs of the two rounds are: that is how much two measures on the same machine
  agree. The margin stated with it is 10%.

The machines are the GitHub runners (`ubuntu-latest`, `windows-latest`). macOS only when asked (the input
`macos` of the workflow): its runners are often queued for a long time or not acquired, and the whole measure
would wait for them. There C++ is `clang++ -O2`, and Swift is measured too. The runners are shared, and their speed changes
from one run to the next: compare the columns of one table, not the tables of two releases. Each table names
the processor, the system, and the version and options of every compiler.

## Running it

The workflow [Benchmarks](.github/workflows/benchmarks.yml) is started by hand with the version to measure,
or by the release workflow of [fly-lang/fly](https://github.com/fly-lang/fly) once a release is published. It
installs that version with the published installer and measures each suite on each system in a job of its
own, side by side; then it publishes the release `v<version>`. Measured again, the release is replaced.

On a machine of your own, with Python 3, Fly and the compilers of the other languages installed:

```sh
python3 run.py --fly ~/.flylang/versions/0.24.0/bin/fly
```

The tables go to `measured/`. `--suites core`, `large`, `self`, `game` or `awfy` measures one part, `--languages` and
`--cases` take a part of the first, `--no-references` leaves out the C and Java programs of the other two,
`--runs` and `--rounds` change the count, `--check` exits with 3 when the rounds differ more than `--margin`.

## Every night

The newest green build of the release branch of Fly in progress is measured every night
(`.github/workflows/nightly.yml`), and its figures are compared with the five measures before it
(`compare.py`). What is compared is what stays the same from one machine to the next: Fly over C++
in each program of the first suite and in each larger program, Fly over C in each program of the Benchmarks Game, and the mean
of Fly over Java in Are We Fast Yet. A time alone changes by a third between two runners, so it is
not compared; and since a ratio still differs by a tenth between two processors, a figure is set
against the measures made on the same processor when there are three of them. The times of Fly on its own sources have no
such ratio: they are compared only with measures on the same processor, with a margin of 25%. A figure more than
15% above the median of the measures before makes the run red,
with the table in its summary. Nothing is published, and a night with no new build is skipped.

## License

Apache License 2.0, like Fly. The programs copied from the Benchmarks Game and Are We Fast Yet keep their own
licenses, named next to them.
