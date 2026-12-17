#!/usr/bin/env python3
"""Runs the benchmarks of Fly against C++, Java and Python and writes their table.

Every program is built once per language, then run ROUNDS x RUNS times, the languages in
turn so that a slow moment of the machine falls on all of them. A run counts only when it
prints the same line as every other language: a program that skips work is refused. The
table gives the shortest time (a shared machine only adds time), the median peak memory and, for the native programs, the size
of the executable; it also says how far apart the shortest runs of the rounds are, which is how
much two measures on this machine can be trusted to agree.

    python3 run.py --fly ~/.flylang/versions/0.24.0/bin/fly \
                   --previous ~/.flylang/versions/0.23.0/bin/fly --out measured
    python3 run.py --merge measured --version 0.24.0   # one README.md from the systems' tables

Only the Python standard library is used: the script runs as it is on Linux, macOS and
Windows.
"""

import argparse
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ["list", "map", "strings", "objects"]
LANGUAGES = ["fly", "previous", "cpp", "rust", "go", "swift", "java", "python"]
NATIVE = ["fly", "previous", "cpp", "rust", "go", "swift"]
EXE = ".exe" if os.name == "nt" else ""


# ── Measuring one process ─────────────────────────────────────────────────────────────────────

def run_once(cmd, cwd):
    """Runs cmd; returns (seconds, peak memory in bytes or None, stdout, exit code)."""
    if os.name == "nt":
        return run_once_windows(cmd, cwd)
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE)
    out = proc.stdout.read()
    _, status, usage = os.wait4(proc.pid, 0)
    seconds = time.perf_counter() - start
    proc.returncode = os.waitstatus_to_exitcode(status)
    # ru_maxrss is in kilobytes on Linux, in bytes on macOS.
    peak = usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024
    return seconds, peak, out.decode("utf-8", "replace"), proc.returncode


def run_once_windows(cmd, cwd):
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE)
    out, _ = proc.communicate()
    seconds = time.perf_counter() - start
    counters = Counters()
    counters.cb = ctypes.sizeof(Counters)
    get_info = ctypes.windll.kernel32.K32GetProcessMemoryInfo
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    peak = None
    if get_info(int(proc._handle), ctypes.byref(counters), counters.cb):
        peak = counters.PeakWorkingSetSize
    return seconds, peak, out.decode("utf-8", "replace"), proc.returncode


# ── Toolchains ────────────────────────────────────────────────────────────────────────────────

def first_line(cmd):
    """The first line a tool prints about its version, stdout or stderr."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    except OSError:
        return None
    text = (res.stdout or "") + (res.stderr or "")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[0] if lines else None


def default_cxx():
    if os.name == "nt":
        return "cl"
    if sys.platform == "darwin":
        return "clang++"
    return "g++"


class Toolchains:
    """What builds and runs each language, its version and its options."""

    def __init__(self, args):
        self.fly = args.fly
        self.previous = args.previous
        self.cxx = args.cxx or default_cxx()
        self.java = args.java
        self.javac = args.javac
        self.python = args.python or sys.executable
        self.go = args.go
        self.rustc = args.rustc
        self.swiftc = args.swiftc
        self.msvc = Path(self.cxx).stem.lower() == "cl"
        self.labels = {"fly": args.fly_label, "previous": args.previous_label}

    def fly_version(self, fly):
        line = first_line([fly, "--version"]) or ""
        m = re.search(r"fly version (\S+)", line)
        return m.group(1) if m else line

    def describe(self, lang):
        """(column title, version line, options) of a language."""
        if lang in ("fly", "previous"):
            fly = self.fly if lang == "fly" else self.previous
            version = self.fly_version(fly)
            label = self.labels[lang] or version
            return f"Fly {label}", f"fly {version}", "-O2 (every run-time check on)"
        if lang == "cpp":
            if self.msvc:
                res = subprocess.run([self.cxx], capture_output=True, text=True)
                version = (res.stderr.splitlines() or [""])[0].strip()
                return "C++", version, "/O2 /EHsc"
            return "C++", first_line([self.cxx, "--version"]), "-O2 -std=c++17"
        if lang == "rust":
            return "Rust", first_line([self.rustc, "--version"]), "rustc -O (opt-level 2: no overflow check)"
        if lang == "go":
            return "Go", first_line([self.go, "version"]), "go build, default options"
        if lang == "swift":
            res = subprocess.run([self.swiftc, "--version"], capture_output=True, text=True)
            lines = [ln.strip() for ln in (res.stdout + res.stderr).splitlines() if "Swift version" in ln]
            return "Swift", lines[0] if lines else "", "swiftc -O (overflow checked)"
        if lang == "java":
            return "Java", first_line([self.java, "-version"]), "javac; java with default options"
        return "Python", first_line([self.python, "--version"]), "CPython, default options"

    def build(self, lang, case, out):
        """Builds one program into out; returns the command that runs it and the executable."""
        src = ROOT / case
        out.mkdir(parents=True, exist_ok=True)
        if lang in ("fly", "previous"):
            fly = self.fly if lang == "fly" else self.previous
            check([fly, "--src-dir", str(src), "-O2", "-o", case, "--out-dir", str(out)])
            exe = out / (case + EXE)
            return [str(exe)], exe
        if lang == "cpp":
            exe = out / (case + EXE)
            if self.msvc:
                check([self.cxx, "/nologo", "/O2", "/EHsc", "/utf-8", str(src / "main.cpp"),
                       f"/Fe:{exe}", f"/Fo:{out}\\"])
            else:
                check([self.cxx, "-O2", "-std=c++17", "-o", str(exe), str(src / "main.cpp")])
            return [str(exe)], exe
        if lang == "rust":
            exe = out / (case + EXE)
            cmd = [self.rustc, "-O", "-o", str(exe), str(src / "main.rs")]
            if os.name == "nt" and shutil.which(self.cxx):
                # The link.exe of MSVC, next to cl.exe: in a bash shell the one of Git, a Unix
                # command, may come first on PATH.
                cmd += ["-C", f"linker={Path(shutil.which(self.cxx)).parent / 'link.exe'}"]
            check(cmd)
            return [str(exe)], exe
        if lang == "go":
            exe = out / (case + EXE)
            check([self.go, "build", "-o", str(exe), str(src / "main.go")])
            return [str(exe)], exe
        if lang == "swift":
            exe = out / case
            check([self.swiftc, "-O", "-o", str(exe), str(src / "main.swift")])
            return [str(exe)], exe
        if lang == "java":
            check([self.javac, "-encoding", "UTF-8", "-d", str(out), str(src / "Main.java")])
            return [self.java, "-cp", str(out), "Main"], None
        return [self.python, str(src / "main.py")], None


def check(cmd):
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit(f"error: {' '.join(cmd)} exited with {res.returncode}")


# ── The system ────────────────────────────────────────────────────────────────────────────────

def cpu_name():
    try:
        if sys.platform.startswith("linux"):
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
        if sys.platform == "darwin":
            return first_line(["sysctl", "-n", "machdep.cpu.brand_string"])
        if os.name == "nt":
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def system_name():
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "darwin":
        return "macos"
    return "windows"


def system_info():
    return {
        "system": system_name(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": cpu_name(),
        "cores": os.cpu_count(),
        "runner": os.environ.get("RUNNER_NAME", ""),
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


# ── Measuring everything ──────────────────────────────────────────────────────────────────────

def measure(args):
    tools = Toolchains(args)
    langs = [lang for lang in LANGUAGES if lang in args.languages]
    if "previous" in langs and not args.previous:
        langs.remove("previous")
    if "swift" in langs and sys.platform != "darwin":
        langs.remove("swift")           # Swift is measured on macOS only
    if "fly" in langs and not args.fly:
        sys.exit("error: --fly names the fly to measure")
    cases = [c for c in CASES if c in args.cases]
    build = Path(args.build).resolve()

    columns = {lang: tools.describe(lang) for lang in langs}
    commands = {}
    sizes = {}
    for case in cases:
        for lang in langs:
            print(f"build {case} {lang}", flush=True)
            cmd, exe = tools.build(lang, case, build / case / lang)
            commands[(case, lang)] = cmd
            sizes[(case, lang)] = exe.stat().st_size if exe else None

    samples = {(case, lang): [] for case in cases for lang in langs}
    outputs = {}
    for rnd in range(args.rounds):
        for run in range(args.runs):
            for case in cases:
                for lang in langs:
                    seconds, peak, out, code = run_once(commands[(case, lang)], build)
                    line = out.strip()
                    print(f"round {rnd + 1} run {run + 1} {case} {lang}: {seconds:.3f} s  {line}", flush=True)
                    if code != 0:
                        sys.exit(f"error: {case} in {lang} exited with {code}")
                    outputs.setdefault(case, {}).setdefault(lang, set()).add(line)
                    samples[(case, lang)].append((rnd, seconds, peak))

    mismatches = []
    for case in cases:
        lines = set().union(*outputs[case].values())
        if len(lines) != 1:
            mismatches.append(case)
            print(f"error: {case} prints different lines: {outputs[case]}", file=sys.stderr)

    # A shared machine can only add time to a run, never take it away: the shortest run of a
    # round is the measure, and the shortest runs of two rounds are compared.
    results = {}
    worst = 0.0
    for case in cases:
        results[case] = {}
        for lang in langs:
            got = samples[(case, lang)]
            times = [s for _, s, _ in got]
            peaks = [p for _, _, p in got if p is not None]
            rounds = [min(s for r, s, _ in got if r == rnd) for rnd in range(args.rounds)]
            spread = (max(rounds) - min(rounds)) / min(rounds) * 100 if len(rounds) > 1 else 0.0
            worst = max(worst, spread)
            results[case][lang] = {
                "seconds": min(times),
                "median": statistics.median(times),
                "max": max(times),
                "rounds": rounds,
                "spread_percent": spread,
                "peak_bytes": int(statistics.median(peaks)) if peaks else None,
                "size_bytes": sizes[(case, lang)],
                "samples": [round(s, 4) for s in times],
            }
        results[case]["line"] = sorted(set().union(*outputs[case].values()))[0]

    data = {
        "machine": system_info(),
        "runs": args.runs,
        "rounds": args.rounds,
        "margin_percent": args.margin,
        "worst_spread_percent": worst,
        "mismatches": mismatches,
        "languages": {lang: {"title": columns[lang][0], "version": columns[lang][1],
                             "options": columns[lang][2]} for lang in langs},
        "results": results,
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = data["machine"]["system"]
    (out / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (out / f"{name}.md").write_text(table(data), encoding="utf-8")
    print(table(data))
    if mismatches:
        sys.exit(1)
    if worst > args.margin:
        print(f"note: two rounds differ by up to {worst:.1f}%, more than the margin of {args.margin}%")
        if args.check:
            sys.exit(3)


# ── The table ─────────────────────────────────────────────────────────────────────────────────

SYSTEM_TITLES = {"linux": "Linux", "macos": "macOS", "windows": "Windows"}


def mb(n):
    return f"{n / 1048576:.0f} MB" if n is not None else "–"


def kb(n):
    return f"{n / 1024:.0f} KB" if n is not None else "–"


def table(data):
    langs = list(data["languages"])
    titles = [data["languages"][lang]["title"] for lang in langs]
    machine = data["machine"]
    lines = [f"## {SYSTEM_TITLES.get(machine['system'], machine['system'])}", ""]
    lines.append(f"{machine['cpu']}, {machine['cores']} cores, {machine['platform']}; {machine['date']}.")
    lines.append(f"Shortest of {data['rounds']} rounds of {data['runs']} runs; the shortest runs of two rounds differ "
                 f"by {data['worst_spread_percent']:.1f}% at most (margin {data['margin_percent']}%). Memory: median.")
    lines.append("")

    def grid(title, cell):
        rows = [f"**{title}**", "", "| Program | " + " | ".join(titles) + " |",
                "|---|" + "---:|" * len(langs)]
        for case, res in data["results"].items():
            rows.append(f"| {case} | " + " | ".join(cell(res, lang) for lang in langs) + " |")
        return rows + [""]

    def seconds(res, lang):
        s = res[lang]["seconds"]
        if "cpp" in res and lang != "cpp":
            return f"{s:.2f} s ({s / res['cpp']['seconds']:.1f}×)"
        return f"{s:.2f} s"

    lines += grid("Time" + (" (× C++)" if "cpp" in langs else ""), seconds)
    lines += grid("Peak memory", lambda res, lang: mb(res[lang]["peak_bytes"]))
    native = [lang for lang in langs if lang in NATIVE]
    if native:
        lines += [f"**Executable size**", "",
                  "| Program | " + " | ".join(data["languages"][lang]["title"] for lang in native) + " |",
                  "|---|" + "---:|" * len(native)]
        for case, res in data["results"].items():
            lines.append(f"| {case} | " + " | ".join(kb(res[lang]["size_bytes"]) for lang in native) + " |")
        lines.append("")

    lines += ["| Language | Version | Options |", "|---|---|---|"]
    for lang in langs:
        info = data["languages"][lang]
        lines.append(f"| {info['title']} | {info['version']} | {info['options']} |")
    lines.append("")
    lines += ["Every program printed the same line in every language:", ""]
    for case, res in data["results"].items():
        lines.append(f"- `{res['line']}`")
    lines.append("")
    return "\n".join(lines)


def merge(folder, version):
    folder = Path(folder)
    parts = []
    for name in ("linux", "macos", "windows"):
        md = folder / f"{name}.md"
        if md.exists():
            parts.append(md.read_text(encoding="utf-8"))
    if not parts:
        sys.exit(f"error: no table in {folder}")
    head = [f"# Fly {version} benchmarks", "",
            "The same four programs in Fly, the release before it, C++, Java and Python, on the GitHub "
            "runners of each system. The runners are shared machines: compare the columns of one table, "
            "not tables of different releases. Sources and method: "
            "[fly-lang/benchmarks](https://github.com/fly-lang/benchmarks).", ""]
    (folder / "README.md").write_text("\n".join(head) + "\n" + "\n".join(parts), encoding="utf-8")
    print(f"wrote {folder / 'README.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fly", help="the fly to measure")
    parser.add_argument("--previous", help="the fly of the release before")
    parser.add_argument("--fly-label", help="the column title of --fly (default: its version)")
    parser.add_argument("--previous-label", help="the column title of --previous (default: its version)")
    parser.add_argument("--cxx", help="the C++ compiler (default: g++, clang++ on macOS, cl on Windows)")
    parser.add_argument("--java", default="java")
    parser.add_argument("--javac", default="javac")
    parser.add_argument("--python", help="the Python to measure (default: this one)")
    parser.add_argument("--go", default="go")
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--swiftc", default="swiftc")
    parser.add_argument("--languages", nargs="+", default=LANGUAGES, choices=LANGUAGES)
    parser.add_argument("--cases", nargs="+", default=CASES, choices=CASES)
    parser.add_argument("--runs", type=int, default=5, help="runs per round (default 5)")
    parser.add_argument("--rounds", type=int, default=2, help="rounds (default 2)")
    parser.add_argument("--margin", type=float, default=10.0,
                        help="how far apart, in percent, the shortest runs of two rounds may be (default 10)")
    parser.add_argument("--check", action="store_true", help="exit with 3 when the rounds differ more than the margin")
    parser.add_argument("--build", default=str(ROOT / "build"), help="where the programs are built")
    parser.add_argument("--out", default=str(ROOT / "measured"), help="where the table is written")
    parser.add_argument("--merge", metavar="DIR", help="write DIR/README.md from the tables of the systems")
    parser.add_argument("--version", help="with --merge: the Fly version the tables measure")
    args = parser.parse_args()
    if args.merge:
        if not args.version:
            sys.exit("error: --merge needs --version")
        merge(args.merge, args.version)
        return
    tools = {"java": args.java, "go": args.go, "rust": args.rustc}
    if sys.platform == "darwin":
        tools["swift"] = args.swiftc
    for lang, tool in tools.items():
        if lang in args.languages and not shutil.which(tool):
            sys.exit(f"error: {tool} is not on PATH (--languages leaves {lang} out)")
    measure(args)


if __name__ == "__main__":
    main()
