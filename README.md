# Fly benchmarks

How fast [Fly](https://flylang.org) programs are, compared with the release of Fly before them, C++, Java and
Python. The tables are measured at each release of Fly, on Linux and Windows, and published as a
[release of this repository](https://github.com/fly-lang/benchmarks/releases), one per version of Fly:
`v0.24.0` holds the tables of Fly 0.24.0 in its notes and, to download, the table and the measures of each
system (`.md`, and `.json` with every run).

The numbers inform: no threshold blocks a release.

## The programs

| Program | What it does |
|---|---|
| [`list`](list) | 5 000 000 integers added to a list, sorted, folded into a checksum |
| [`map`](map) | 2 000 000 words counted in a hash map of strings |
| [`strings`](strings) | a text of 1 000 000 lines built by appending, split back into lines, each line parsed |
| [`objects`](objects) | binary trees of small objects created and released, about 15 000 000 nodes |

Each folder holds the same program in the five languages: `main.fly`, `main.cpp`, `Main.java`, `main.py`.

- **Same input.** No program reads a file: each makes its data with the same generator,
  `x = x * 48271 % 2147483647` from `x = 42`, which gives the same numbers in every language without an
  overflow.
- **Same result.** Each program prints one line, and a measure counts only when every language prints the
  same line: a program that leaves work out is refused.
- **Same algorithm, written the usual way of each language**: Fly's `List`, `Map` and classes, the C++
  standard library, `ArrayList` and `HashMap` in Java, `list` and `dict` in Python. Nothing is tuned by
  hand. Fly and C++ release their objects with `delete`; Java and Python have a garbage collector.

## How it is measured

| Language | Built and run with |
|---|---|
| Fly, Fly before | `fly -O2`, every run-time check on (index, overflow, null), as a program ships |
| C++ | `g++ -O2` on Linux, `clang++ -O2` on macOS, `cl /O2 /EHsc` on Windows |
| Java | `javac`, then `java` with its default options (Temurin 21) |
| Python | CPython 3.13 |

[`run.py`](run.py) builds every program once, then runs them 2 rounds of 5 times, the languages in turn so
that a slow moment of the machine falls on all of them. A table gives:

- the **shortest time** of the whole process, start of the JVM or of the interpreter included, and how many
  times the C++ time it is: a shared machine can only add time to a run, so the shortest run is the one the
  machine disturbed least (every run is kept in the `.json`, with the median);
- the **median peak memory** of the process (resident set on Linux and macOS, working set on Windows);
- the **size of the executable** for Fly and C++;
- how far apart the shortest runs of the two rounds are: that is how much two measures on the same machine
  agree. The margin stated with it is 10%.

The machines are the GitHub runners (`ubuntu-latest`, `windows-latest`). macOS is left out for now: its
runners are often queued for a long time, and the whole measure would wait for them; `run.py` measures there
too (`clang++`), and the workflow takes it back by adding `macos-latest` to its matrix. The runners are shared,
and their speed changes from one run to the next: compare the columns of one table, not the tables of two
releases. Each table names the processor, the system, and the version and options of every compiler.

## Running it

The workflow [Benchmarks](.github/workflows/benchmarks.yml) is started by hand with the version to measure
(and, if wanted, the version to compare it with), or by the release workflow of
[fly-lang/fly](https://github.com/fly-lang/fly) once a release is published. It installs both versions with
the published installer, measures on each system and publishes the release `v<version>`; measured again, the release is replaced.

On a machine of your own, with Python 3, a C++ compiler, a JDK and Fly installed:

```sh
python3 run.py --fly ~/.flylang/versions/0.24.0/bin/fly --previous ~/.flylang/versions/0.23.0/bin/fly
```

The tables go to `measured/`. `--languages` and `--cases` take a part, `--runs` and `--rounds` change
the count, `--check` exits with 3 when the rounds differ more than `--margin`.

## License

Apache License 2.0, like Fly.
