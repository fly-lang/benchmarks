#!/usr/bin/env python3
"""Compares one measure of a branch of Fly with the measures before it.

    python3 compare.py NOW BEFORE [BEFORE...]

Each folder holds the tables of one run of the Benchmarks workflow (linux.json, windows.json). What
is compared is what stays the same from one machine to the next: Fly over C++ in each program of the
core suite and in each larger program, Fly over C in each program of the Benchmarks Game, and the geometric mean of Fly over
Java in Are We Fast Yet. A time alone changes by a third between two runners, and Java more than
the others, so neither is compared.

Fly building and testing itself has no other language beside it: its times are compared, but only
with the measures made on the same processor, and with a wider margin (25%).

The runners are not one kind of machine, and Fly over C++ in one program differs by a tenth between
two processors (the same build: map 1.02 on one, 0.90 on another). So a figure is compared with the
last five measures made on the same processor, when there are at least three: more than 15% above
their median is a regression. Else it is compared with the measures on every processor, and is a
regression only when it is more than 15% above the highest of them: above their median it may be
the processor and not Fly.

With a regression the exit code is 3; the table goes to standard output as Markdown. With fewer
than three measures before, the table is written and nothing is judged. The folders BEFORE are
given from the oldest to the newest.
"""
import json
import math
import os
import statistics
import sys

WORSE = 1.15        # a figure this many times the ones before is a regression
WORSE_TIME = 1.25   # the same for a time, which the load of the runner moves more than a ratio
ENOUGH = 3          # measures needed before one is judged
LAST = 5            # measures on the same processor a figure is compared with


def figures(folder):
    """The figures of the run in `folder`, by name, and the processor each one was measured on:
    every suite of a system runs in a job of its own, so on a machine of its own."""
    out = {}
    cpus = {}

    def put(name, value, suite):
        out[name] = value
        cpus[name] = suite.get("machine", {}).get("cpu", "")

    for system in ("linux", "windows"):
        path = os.path.join(folder, system + ".json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key in ("core", "large"):
            suite = data.get(key, {})
            for name, row in suite.get("results", {}).items():
                if "fly" in row and "cpp" in row:
                    put(f"{system}: {name}, Fly ÷ C++", row["fly"]["seconds"] / row["cpp"]["seconds"], suite)
        suite = data.get("game", {})
        for name, row in suite.get("results", {}).items():
            if "fly" in row and "c" in row:
                put(f"{system}: {row.get('title', name)}, Fly ÷ C", row["fly"]["seconds"] / row["c"]["seconds"], suite)
            if "fly" in row and "cpp" in row:
                put(f"{system}: {row.get('title', name)}, Fly ÷ C++ (Benchmarks Game)",
                    row["fly"]["seconds"] / row["cpp"]["seconds"], suite)
        suite = data.get("self", {})
        for name, row in suite.get("results", {}).items():
            put(f"{system}: {row.get('title', name)}, seconds", row["seconds"], suite)
        suite = data.get("awfy", {})
        logs = [math.log(row["fly"]["seconds"] / row["java"]["seconds"])
                for row in suite.get("results", {}).values() if "fly" in row and "java" in row]
        if logs:
            put(f"{system}: Are We Fast Yet, mean of Fly ÷ Java", math.exp(sum(logs) / len(logs)), suite)
    return out, cpus


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    now, cpus = figures(sys.argv[1])
    before = [figures(folder) for folder in sys.argv[2:]]
    before = [b for b in before if b[0]]
    if not now:
        sys.exit(f"error: no tables in {sys.argv[1]}")
    lines = ["## Against the measures before", "",
             f"{len(before)} measure(s) before this one. A figure more than {round((WORSE - 1) * 100)}% above "
             f"the median of the same processor is a regression ({round((WORSE_TIME - 1) * 100)}% for a time); with "
             f"fewer than {ENOUGH} of those, above the highest of every processor. Fewer than {ENOUGH} in all are "
             "not enough to judge.", "",
             "| Figure | Now | Median before | Of | Change | | Processor |", "|---|---:|---:|---|---:|---|---|"]
    worse = []
    for name in sorted(now):
        past = [b[name] for b, c in before if name in b and c.get(name) == cpus[name]][-LAST:]
        of = "the same processor"
        time = name.endswith(", seconds")
        limit = WORSE_TIME if time else WORSE
        if len(past) < ENOUGH and not time:
            past = [b[name] for b, c in before if name in b]
            of = "every processor"
        if not past:
            lines.append(f"| {name} | {now[name]:.2f} | | | | new | {cpus[name]} |")
            continue
        median = statistics.median(past)
        base = median if of == "the same processor" else max(past)
        change = (now[name] / median - 1) * 100
        mark = ""
        if len(past) >= ENOUGH and now[name] > base * limit:
            mark = "**slower**"
            worse.append(name)
        lines.append(f"| {name} | {now[name]:.2f} | {median:.2f} | {len(past)} on {of} | {change:+.0f}% | {mark} | "
                     f"{cpus[name]} |")
    lines.append("")
    lines.append(f"**{len(worse)} regression(s).**" if worse else "No regression.")
    print("\n".join(lines))
    sys.exit(3 if worse else 0)


if __name__ == "__main__":
    main()
