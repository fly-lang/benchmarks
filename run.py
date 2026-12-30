#!/usr/bin/env python3
"""Runs the benchmarks of Fly against C++, Rust, Go, Java and Python, its larger programs against
C++, Rust, Go and Java, the Benchmarks Game and Are We Fast Yet beside their C and Java programs, and
Fly building and testing itself, and writes their tables.

Every program is built once per language, then run ROUNDS x RUNS times, the languages in
turn so that a slow moment of the machine falls on all of them. A run counts only when it
prints the same line as every other language: a program that skips work is refused. The
table gives the shortest time (a shared machine only adds time), the median peak memory and, for the native programs, the size
of the executable; it also says how far apart the shortest runs of the rounds are, which is how
much two measures on this machine can be trusted to agree.

    python3 run.py --fly ~/.flylang/versions/0.24.0/bin/fly --out measured
    python3 run.py --merge measured --version 0.24.0   # one README.md from the systems' tables

Only the Python standard library is used: the script runs as it is on Linux, macOS and
Windows.
"""

import argparse
import hashlib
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
LANGUAGES = ["fly", "cpp", "rust", "go", "swift", "java", "python"]
NATIVE = ["fly", "c", "cpp", "rust", "go", "swift"]
# The larger programs, in large/: each in Fly, C, C++, Rust, Go and Java.
LARGE = ["words", "rows"]
# The rows of the file that `rows` reads (the One Billion Row Challenge has 1 000 000 000).
ROWS = 20000000
LARGE_LANGUAGES = ["fly", "c", "cpp", "rust", "go", "java"]
EXE = ".exe" if os.name == "nt" else ""


# ── Measuring one process ─────────────────────────────────────────────────────────────────────

class Output:
    """What a process prints: kept as text, or only its SHA-256 when it is large."""

    def __init__(self, digest, text=False):
        self.hash = hashlib.sha256() if digest else None
        self.text = text
        self.parts = []

    def read(self, stream):
        held = b""
        while True:
            chunk = stream.read(1 << 20)
            if not chunk:
                break
            if self.text:
                # A line ends with CR LF on Windows: the digest is the one of LF.
                chunk = held + chunk
                held = b"\r" if chunk.endswith(b"\r") else b""
                chunk = chunk[:len(chunk) - len(held)].replace(b"\r\n", b"\n")
            if self.hash:
                self.hash.update(chunk)
            else:
                self.parts.append(chunk)
        if held:
            if self.hash:
                self.hash.update(held)
            else:
                self.parts.append(held)

    def value(self):
        if self.hash:
            return self.hash.hexdigest()
        return b"".join(self.parts).decode("utf-8", "replace")


def run_once(cmd, cwd, stdin=None, digest=False, text=False, env=None):
    """Runs cmd, its standard input from the file stdin; returns (seconds, peak memory in bytes
    or None, stdout or its SHA-256 when digest, exit code). On Linux and macOS the peak is the one
    of the largest process among cmd and those it waited for; on Windows, of cmd alone."""
    with open(stdin, "rb") if stdin else open(os.devnull, "rb") as source:
        if os.name == "nt":
            return run_once_windows(cmd, cwd, source, digest, text, env)
        out = Output(digest, text)
        start = time.perf_counter()
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=source, stdout=subprocess.PIPE, env=env)
        out.read(proc.stdout)
        _, status, usage = os.wait4(proc.pid, 0)
        seconds = time.perf_counter() - start
        proc.returncode = os.waitstatus_to_exitcode(status)
    # ru_maxrss is in kilobytes on Linux, in bytes on macOS.
    peak = usage.ru_maxrss if sys.platform == "darwin" else usage.ru_maxrss * 1024
    return seconds, peak, out.value(), proc.returncode


def run_once_windows(cmd, cwd, source, digest, text, env=None):
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

    out = Output(digest, text)
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=source, stdout=subprocess.PIPE, env=env)
    out.read(proc.stdout)
    proc.wait()
    seconds = time.perf_counter() - start
    counters = Counters()
    counters.cb = ctypes.sizeof(Counters)
    get_info = ctypes.windll.kernel32.K32GetProcessMemoryInfo
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    peak = None
    if get_info(int(proc._handle), ctypes.byref(counters), counters.cb):
        peak = counters.PeakWorkingSetSize
    return seconds, peak, out.value(), proc.returncode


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
        self.cxx = args.cxx or default_cxx()
        self.java = args.java
        self.javac = args.javac
        self.python = args.python or sys.executable
        self.go = args.go
        self.rustc = args.rustc
        self.swiftc = args.swiftc
        self.msvc = Path(self.cxx).stem.lower() == "cl"
        # The C compiler that goes with the C++ one: gcc with g++, clang with clang++, cl with cl.
        self.cc = {"g++": "gcc", "clang++": "clang"}.get(Path(self.cxx).name, self.cxx)
        self.label = args.fly_label

    def fly_version(self, fly):
        line = first_line([fly, "--version"]) or ""
        m = re.search(r"fly version (\S+)", line)
        return m.group(1) if m else line

    def describe(self, lang):
        """(column title, version line, options) of a language."""
        if lang == "fly":
            version = self.fly_version(self.fly)
            label = self.label or version
            return f"Fly {label}", f"fly {version}", "-O2 (every run-time check on)"
        if lang == "cpp":
            if self.msvc:
                res = subprocess.run([self.cxx], capture_output=True, text=True)
                version = (res.stderr.splitlines() or [""])[0].strip()
                return "C++", version, "/O2 /std:c++17 /EHsc"
            return "C++", first_line([self.cxx, "--version"]), "-O2 -std=c++17 -pthread"
        if lang == "c":
            if self.msvc:
                res = subprocess.run([self.cxx], capture_output=True, text=True)
                version = (res.stderr.splitlines() or [""])[0].strip()
                return "C", version, "/O2 /std:c17"
            return "C", first_line([self.cc, "--version"]), "-O2 -std=c11 -pthread"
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

    def build(self, lang, case, out, src=None):
        """Builds the program of case (in src, by default the folder of the case) into out;
        returns the command that runs it and the executable."""
        src = src or ROOT / case
        out.mkdir(parents=True, exist_ok=True)
        if lang == "fly":
            check([self.fly, "--src-dir", str(src), "-O2", "-o", case, "--out-dir", str(out)])
            exe = out / (case + EXE)
            return [str(exe)], exe
        if lang == "cpp":
            exe = out / (case + EXE)
            if self.msvc:
                check([self.cxx, "/nologo", "/O2", "/std:c++17", "/EHsc", "/utf-8", str(src / "main.cpp"),
                       f"/Fe:{exe}", f"/Fo:{out}\\"])
            else:
                check([self.cxx, "-O2", "-std=c++17", "-pthread", "-o", str(exe), str(src / "main.cpp")])
            return [str(exe)], exe
        if lang == "c":
            exe = out / (case + EXE)
            include = ROOT / "large" / "include"
            if self.msvc:
                check([self.cxx, "/nologo", "/O2", "/std:c17", "/utf-8", f"/I{include}", str(src / "main.c"),
                       f"/Fe:{exe}", f"/Fo:{out}\\"])
            else:
                check([self.cc, "-O2", "-std=c11", "-pthread", f"-I{include}", "-o", str(exe), str(src / "main.c")])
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
    if not args.fly:
        sys.exit("error: --fly names the fly to measure")
    build = Path(args.build).resolve()
    data = {"machine": system_info(), "margin_percent": args.margin}
    failed = False
    worst = 0.0
    if "core" in args.suites:
        data["core"] = measure_core(args, tools, build / "core")
        data["core"]["machine"] = system_info()
        failed = failed or bool(data["core"]["mismatches"])
        worst = max(worst, data["core"]["worst_spread_percent"])
    if "large" in args.suites:
        data["large"] = measure_core(args, tools, build / "large", True)
        data["large"]["machine"] = system_info()
        failed = failed or bool(data["large"]["mismatches"])
        worst = max(worst, data["large"]["worst_spread_percent"])
    if "self" in args.suites:
        data["self"] = measure_self(args, tools)
        data["self"]["machine"] = system_info()
        worst = max(worst, data["self"]["worst_spread_percent"])
    if "game" in args.suites:
        data["game"] = measure_game(args, tools, build / "game")
        data["game"]["machine"] = system_info()
        worst = max(worst, data["game"]["worst_spread_percent"])
    if "awfy" in args.suites:
        data["awfy"] = measure_awfy(args, tools, build / "awfy")
        data["awfy"]["machine"] = system_info()
        worst = max(worst, data["awfy"]["worst_spread_percent"])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = data["machine"]["system"]
    (out / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (out / f"{name}.md").write_text(table(data), encoding="utf-8")
    print(table(data))
    if failed:
        sys.exit(1)
    if worst > args.margin:
        print(f"note: two rounds differ by up to {worst:.1f}%, more than the margin of {args.margin}%")
        if args.check:
            sys.exit(3)


def summary(got, rounds):
    """The measure of one program in one language from its runs: (round, seconds, peak)."""
    times = [s for _, s, _ in got]
    peaks = [p for _, _, p in got if p is not None]
    # A shared machine can only add time to a run, never take it away: the shortest run of a
    # round is the measure, and the shortest runs of two rounds are compared.
    best = [min(s for r, s, _ in got if r == rnd) for rnd in range(rounds)]
    spread = (max(best) - min(best)) / min(best) * 100 if len(best) > 1 else 0.0
    return {
        "seconds": min(times),
        "median": statistics.median(times),
        "max": max(times),
        "rounds": best,
        "spread_percent": spread,
        "peak_bytes": int(statistics.median(peaks)) if peaks else None,
        "samples": [round(s, 4) for s in times],
    }


def describe_all(tools, langs):
    columns = {lang: tools.describe(lang) for lang in langs}
    return {lang: {"title": columns[lang][0], "version": columns[lang][1], "options": columns[lang][2]}
            for lang in langs}


def make_rows(path, n):
    """The file that `rows` reads: n lines `<station>;<temperature>`, 413 stations, one decimal,
    from the generator of the other programs. Lines end with LF on every system."""
    names = [f"Station {k:03d}" for k in range(413)]
    x = 42
    with open(path, "w", encoding="ascii", newline="\n") as f:
        block = []
        for _ in range(n):
            x = x * 48271 % 2147483647
            name = names[x % 413]
            x = x * 48271 % 2147483647
            t = x % 1999 - 999
            block.append(f"{name};{'-' if t < 0 else ''}{abs(t) // 10}.{abs(t) % 10}\n")
            if len(block) == 100000:
                f.write("".join(block))
                block = []
        f.write("".join(block))


def short(line):
    """A printed line as a table shows it: a long one by its start and its SHA-256."""
    if len(line) <= 160:
        return line
    digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
    return f"{line[:100]}… ({len(line)} characters, SHA-256 {digest[:16]}…)"


def measure_core(args, tools, build, large=False):
    """The four programs in every language, or the larger ones (large) in theirs; every language
    must print the same line."""
    langs = [lang for lang in LANGUAGES if lang in args.languages]
    if "swift" in langs and sys.platform != "darwin":
        langs.remove("swift")           # Swift is measured on macOS only
    cases = [c for c in CASES if c in args.cases]
    if large:
        # C comes with C++: the same compiler builds both.
        langs = [lang for lang in LARGE_LANGUAGES
                 if lang in args.languages or (lang == "c" and "cpp" in args.languages)]
        cases = LARGE

    commands = {}
    sizes = {}
    for case in cases:
        for lang in langs:
            print(f"build {case} {lang}", flush=True)
            cmd, exe = tools.build(lang, case, build / case / lang, ROOT / "large" / case if large else None)
            commands[(case, lang)] = cmd
            sizes[(case, lang)] = exe.stat().st_size if exe else None
    if "rows" in cases and large:
        rows = build / f"rows-{ROWS}.txt"
        if not rows.exists():
            print(f"make {rows.name}", flush=True)
            make_rows(rows, ROWS)
        for lang in langs:
            commands[("rows", lang)] = commands[("rows", lang)] + [str(rows)]

    samples = {(case, lang): [] for case in cases for lang in langs}
    outputs = {}
    for rnd in range(args.rounds):
        for run in range(args.runs):
            for case in cases:
                for lang in langs:
                    seconds, peak, out, code = run_once(commands[(case, lang)], build)
                    line = out.strip()
                    print(f"round {rnd + 1} run {run + 1} {case} {lang}: {seconds:.3f} s  {short(line)}", flush=True)
                    if code != 0:
                        sys.exit(f"error: {case} in {lang} exited with {code}")
                    outputs.setdefault(case, {}).setdefault(lang, set()).add(line)
                    samples[(case, lang)].append((rnd, seconds, peak))

    mismatches = []
    for case in cases:
        lines = set().union(*outputs[case].values())
        if len(lines) != 1:
            mismatches.append(case)
            shown = {lang: sorted(short(ln) for ln in got) for lang, got in outputs[case].items()}
            print(f"error: {case} prints different lines: {shown}", file=sys.stderr)

    results = {}
    worst = 0.0
    for case in cases:
        results[case] = {}
        for lang in langs:
            results[case][lang] = summary(samples[(case, lang)], args.rounds)
            results[case][lang]["size_bytes"] = sizes[(case, lang)]
            worst = max(worst, results[case][lang]["spread_percent"])
        results[case]["line"] = short(sorted(set().union(*outputs[case].values()))[0])
    return {"runs": args.runs, "rounds": args.rounds, "worst_spread_percent": worst,
            "mismatches": mismatches, "languages": describe_all(tools, langs), "results": results}


def build_arch(tools, root, stage, env):
    """The module of this machine's processor, fly.arch.<family>, into the stage just built: it has
    a manifest of its own, which `fly build` at the root does not read, and the suites of the
    compiler have programs that import it. Outside the measured time. A Fly older than the module
    has no such directory, and nothing is built."""
    family = "x86" if platform.machine().lower() in ("x86_64", "amd64") else "aarch64"
    for where in (root / "arch" / family, root / "std" / "arch" / family):
        if (where / "Manifest.fly").exists():
            res = subprocess.run([str(Path(tools.fly).resolve()), "build", "--profile", "dist",
                                  "--out-dir", str(stage)], cwd=where, env=env, capture_output=True, text=True)
            if res.returncode != 0:
                sys.exit(f"error: fly build of {where} exited with {res.returncode}:\n"
                         f"{(res.stdout + res.stderr)[-3000:]}")
            return


def measure_self(args, tools):
    """Fly at work on its own sources (--fly-source: a checkout of fly-lang/fly at the commit of
    the measured fly, after its stage 0): the measured fly builds the whole of Fly, as stage 2 of
    the bootstrap does, then the compiler it built compiles and runs the suites of the compiler."""
    root = Path(args.fly_source).resolve()
    windows = os.name == "nt"
    stage = root / ".fly" / "bootstrap" / "stage2"
    env = dict(os.environ, STAGE="2", FLY_BUNDLE_LLVM="1")
    # The script of the suites takes $FLY when it is set: it must take the compiler just built.
    env.pop("FLY", None)
    programs = {
        "build": {
            "title": "Fly builds Fly",
            "what": "`fly build --profile dist` on the sources of Fly: runtime, standard library, compiler, "
                    "`fly`, `fly-lsp` and `fly-registry`, about 150 000 lines, optimized and linked",
            "cmd": [str(Path(tools.fly).resolve()), "build", "--profile", "dist", "--out-dir",
                    ".fly/bootstrap/stage2"],
        },
        "suites": {
            "title": "The suites of the compiler",
            "what": "the compiler just built compiles its own suites, the conformance suites and the driver's "
                    "with its sources, and runs them: thousands of small programs parsed, checked and compiled",
            "cmd": (["pwsh", "-NoProfile", "-File", "ci\\windows\\test_compiler.ps1"] if windows
                    else ["bash", "ci/linux/test_compiler.sh"]),
        },
    }
    samples = {name: [] for name in programs}
    for rnd in range(args.self_rounds):
        for name, program in programs.items():
            if name == "build" and stage.exists():
                shutil.rmtree(stage)
            seconds, peak, out, code = run_once(program["cmd"], root, env=env)
            print(f"round {rnd + 1} {name}: {seconds:.1f} s", flush=True)
            if code != 0:
                # The script of the suites keeps what the compiler said in its own logs.
                for log in sorted((root / ".fly" / "bootstrap" / "test").glob("_oneshot_*.log")):
                    text = log.read_text(encoding="utf-8", errors="replace")
                    lines = [ln for ln in text.splitlines() if "error" in ln.lower()]
                    print(f"── {log.name}\n" + "\n".join(lines[:40]), file=sys.stderr)
                # The end of what it printed: the script of the suites names there the ones that failed.
                sys.exit(f"error: {name} exited with {code}:\n{out[-3000:]}")
            if name == "build":
                build_arch(tools, root, stage, env)
            samples[name].append((rnd, seconds, None if windows else peak))
    results = {}
    worst = 0.0
    for name, program in programs.items():
        results[name] = summary(samples[name], args.self_rounds)
        results[name]["title"] = program["title"]
        results[name]["what"] = program["what"]
        worst = max(worst, results[name]["spread_percent"])
    return {"rounds": args.self_rounds, "worst_spread_percent": worst,
            "languages": describe_all(tools, ["fly"]), "results": results}


def self_table(data, margin):
    m = data["machine"]
    lines = ["### Fly on its own sources", "",
             "What Fly does most on a developer's machine, measured on Fly itself: the measured compiler "
             "builds the whole of Fly, then the suites of the compiler are compiled and run. There is no "
             "other language beside it: these times are compared from one version of Fly to the next, on "
             f"the same processor, and they use every core ({m['cores']} here).", "",
             machine_line(data),
             f"Shortest of {data['rounds']} runs, which differ by {data['worst_spread_percent']:.1f}% at most "
             f"(margin {margin}%).", "",
             "| Program | What it does | Time | Largest process |", "|---|---|---:|---:|"]
    for res in data["results"].values():
        lines.append(f"| {res['title']} | {res['what']} | {res['seconds']:.1f} s | {mb(res['peak_bytes'])} |")
    lines.append("")
    lines += languages_table(data["languages"])
    return lines


def references_here():
    """True when the reference programs can be built here: Linux with gcc, g++, javac and taskset."""
    return (sys.platform.startswith("linux") and shutil.which("gcc") is not None and
            shutil.which("g++") is not None and shutil.which("javac") is not None and
            shutil.which("taskset") is not None)


def rust_game(rustc, ref, source, out, case):
    """Build the Rust program of the Benchmarks Game: rustc with the published options, or cargo with
    the same ones when the program needs a crate."""
    out.mkdir(parents=True, exist_ok=True)
    exe = out / case
    if "crates" not in ref:
        check([rustc] + ref["flags"] + [str(source), "-o", str(exe)])
        return exe
    deps = "".join(f'{name} = "{version}"\n' for name, version in ref["crates"].items())
    (out / "Cargo.toml").write_text(f'[package]\nname = "{case}"\nversion = "0.0.0"\nedition = "2015"\n\n'
                                    f'[[bin]]\nname = "{case}"\npath = "{source}"\n\n[dependencies]\n{deps}\n'
                                    "[profile.release]\nopt-level = 3\ncodegen-units = 1\n", encoding="utf-8")
    env = dict(os.environ, RUSTFLAGS="-C target-cpu=ivybridge", CARGO_TARGET_DIR=str(out / "target"))
    if subprocess.run(["cargo", "build", "--release", "--manifest-path", str(out / "Cargo.toml")], env=env).returncode:
        sys.exit(f"error: cargo did not build {case}")
    shutil.copy2(out / "target" / "release" / case, exe)
    return exe


def vector_instructions(exe, source):
    """How many vector instructions the x86-64 executable holds, and whether its source names them."""
    if shutil.which("objdump") is None:
        return None
    code = subprocess.run(["objdump", "-d", "--no-show-raw-insn", str(exe)], capture_output=True, text=True).stdout
    return {"double": len(re.findall(r"\tv?(?:add|sub|mul|div|sqrt|addsub|hadd)pd\b", code)),
            "shuffle": len(re.findall(r"\tv?pshufb\b", code)),
            "hand": re.search(r"\b_mm(?:256)?_", source.read_text(encoding="utf-8")) is not None}


def pinned(cmd):
    """cmd bound to the first core on Linux: the published single-core times are compared."""
    if sys.platform.startswith("linux") and shutil.which("taskset"):
        return ["taskset", "-c", "0"] + cmd
    return cmd


def measure_game(args, tools, build):
    """The Benchmarks Game programs in Fly at the sizes of the published results, beside the C, C++,
    Rust and Java programs of the Benchmarks Game when they can be built here; every output must have the
    known SHA-256."""
    config = json.loads((ROOT / "game" / "cases.json").read_text(encoding="utf-8"))
    # A case with "of" is a second Fly program of that case, written for the processors of "arch": it is
    # measured only on those, beside the references of its case (their times are the ones measured there).
    cases = {name: spec for name, spec in config["cases"].items()
             if "arch" not in spec or platform.machine() in spec["arch"]}
    refs = references_here() and not args.no_references
    rust = refs and shutil.which(tools.rustc) is not None and shutil.which("cargo") is not None
    langs = ["fly"] + (["c", "cpp"] + (["rust"] if rust else []) + ["java"] if refs else [])
    columns = {"fly": tools.describe("fly")}
    if refs:
        columns["c"] = ("C gcc", first_line(["gcc", "--version"]), "the published make line, -O3 -march=ivybridge")
        columns["cpp"] = ("C++ g++", first_line(["g++", "--version"]),
                          "the published make line, -O3 -march=ivybridge")
        if rust:
            columns["rust"] = ("Rust", first_line([tools.rustc, "--version"]),
                               "the published make line, opt-level 3, target-cpu ivybridge (no overflow check)")
        columns["java"] = ("Java", first_line([tools.java, "-version"]), "javac; java with default options (HotSpot)")
    commands = {}
    vectors = {}
    for case in cases:
        src = ROOT / "game" / case
        out = build / case
        print(f"build game {case}", flush=True)
        cmd, _ = tools.build("fly", case, out / "fly", src)
        commands[(case, "fly")] = cmd + cases[case].get("args", [])
        if refs and "of" in cases[case]:
            vectors[case] = dict(vectors[cases[case]["of"]],
                                 fly=vector_instructions(commands[(case, "fly")][0], src / "main.fly"))
        elif refs:
            ref = cases[case]["ref"]
            (out / "c").mkdir(parents=True, exist_ok=True)
            exe = out / "c" / case
            flags = [f.replace("{include}", str(ROOT / "game" / "include")) for f in ref["c"]["flags"]]
            check(["gcc"] + flags + [str(src / "ref" / f"{case}.c"), "-o", str(exe)] + ref["c"]["libs"])
            commands[(case, "c")] = [str(exe)] + cases[case].get("args", ["0"])
            (out / "cpp").mkdir(parents=True, exist_ok=True)
            exe = out / "cpp" / case
            check(["g++"] + ref["cpp"]["flags"] + [str(src / "ref" / f"{case}.cpp"), "-o", str(exe)] +
                  ref["cpp"]["libs"])
            commands[(case, "cpp")] = [str(exe)] + cases[case].get("args", ["0"])
            if rust:
                exe = rust_game(tools.rustc, ref["rust"], src / "ref" / f"{case}.rs", out / "rust", case)
                commands[(case, "rust")] = [str(exe)] + cases[case].get("args", ["0"])
            sources = {"fly": src / "main.fly", "c": src / "ref" / f"{case}.c", "cpp": src / "ref" / f"{case}.cpp",
                       "rust": src / "ref" / f"{case}.rs"}
            vectors[case] = {lang: vector_instructions(commands[(case, lang)][0], sources[lang])
                             for lang in langs if lang != "java"}
            print(f"vector instructions {case}: {vectors[case]}", flush=True)
            (out / "java").mkdir(parents=True, exist_ok=True)
            cls = ref["java"]["class"]
            check([tools.javac, "-encoding", "UTF-8", "-d", str(out / "java"), str(src / "ref" / f"{cls}.java")])
            commands[(case, "java")] = [tools.java, "-cp", str(out / "java"), cls] + cases[case].get("args", ["0"])
    # The input of a program that reads one: the output of fasta, made once by the measured fly.
    inputs = {}
    for case, spec in cases.items():
        if "stdin" in spec:
            maker, size = spec["stdin"]
            path = build / f"{maker}-{size}.txt"
            if not path.exists():
                with open(path, "wb") as f:
                    subprocess.run(commands[(maker, "fly")][:-1] + [size], stdout=f, check=True)
            inputs[case] = path

    samples = {(case, lang): [] for case in cases for lang in langs}
    for rnd in range(args.game_rounds):
        for run in range(args.game_runs):
            for case, spec in cases.items():
                for lang in langs if "of" not in spec else ["fly"]:
                    seconds, peak, digest, code = run_once(pinned(commands[(case, lang)]), build, inputs.get(case),
                                                           True, spec.get("text", False))
                    print(f"round {rnd + 1} run {run + 1} {case} {lang}: {seconds:.3f} s", flush=True)
                    if code != 0:
                        sys.exit(f"error: {case} in {lang} exited with {code}")
                    if digest != spec["sha256"]:
                        sys.exit(f"error: the output of {case} in {lang} is not the published one ({digest})")
                    samples[(case, lang)].append((rnd, seconds, peak))

    results = {}
    worst = 0.0
    for case, spec in cases.items():
        base = spec.get("of", case)
        results[case] = {"title": spec["title"], "size": spec["size"], "ref": cases[base]["ref"]}
        if case in vectors:
            results[case]["vectors"] = vectors[case]
        for lang in langs:
            if lang != "fly" and base != case:
                results[case][lang] = results[base][lang]
                continue
            results[case][lang] = summary(samples[(case, lang)], args.game_rounds)
            worst = max(worst, results[case][lang]["spread_percent"])
    return {"runs": args.game_runs, "rounds": args.game_rounds, "worst_spread_percent": worst,
            "pinned": sys.platform.startswith("linux"), "published": config["published"],
            "languages": {k: {"title": v[0], "version": v[1], "options": v[2]} for k, v in columns.items()},
            "results": results}


def harness_times(out, name):
    """The time of each iteration a harness of Are We Fast Yet printed, in seconds."""
    return [int(t) / 1e6 for t in re.findall(name + r": iterations=1 runtime: (\d+)\s*us", out)]


def measure_awfy(args, tools, build):
    """The benchmarks of Are We Fast Yet in Fly, run by their harness, beside their Java version run
    by its own harness when it can be built here. Each harness prints the time of each iteration and
    fails when the result is not the published one. Java is measured after it has warmed up: the
    median of the second half of its iterations."""
    config = json.loads((ROOT / "awfy" / "cases.json").read_text(encoding="utf-8"))
    java_here = shutil.which(tools.javac) is not None and not args.no_references
    langs = ["fly"] + (["java"] if java_here else [])
    columns = {"fly": tools.describe("fly")}
    commands = {}
    print("build awfy fly", flush=True)
    cmd, _ = tools.build("fly", "awfy", build / "fly", ROOT / "awfy")
    commands["fly"] = cmd
    if java_here:
        print("build awfy java", flush=True)
        sources = [str(p) for p in sorted((ROOT / "awfy" / "java" / "src").rglob("*.java"))]
        (build / "java").mkdir(parents=True, exist_ok=True)
        check([tools.javac, "-encoding", "UTF-8", "-nowarn", "-d", str(build / "java")] + sources)
        commands["java"] = [tools.java, "-cp", str(build / "java"), "Harness"]
        columns["java"] = ("Java", first_line([tools.java, "-version"]),
                           f"the Java harness of Are We Fast Yet, {config['java_iterations']} iterations, "
                           "the second half counted (after warmup)")
    iterations = {"fly": config["iterations"], "java": config["java_iterations"]}
    samples = {(name, lang): [] for name in config["benchmarks"] for lang in langs}
    for rnd in range(args.awfy_rounds):
        for name, inner in config["benchmarks"].items():
            for lang in langs:
                n = iterations[lang]
                seconds, peak, out, code = run_once(commands[lang] + [name, str(n), str(inner)], build)
                times = harness_times(out, name)
                if code != 0 or len(times) != n:
                    sys.exit(f"error: {name} in {lang} failed (exit {code}):\n{out}")
                if lang == "java":
                    times = times[n // 2:]
                print(f"round {rnd + 1} {name} {lang}: median {statistics.median(times) * 1000:.1f} ms", flush=True)
                samples[(name, lang)].append((rnd, times, peak))

    results = {}
    worst = 0.0
    for name, inner in config["benchmarks"].items():
        results[name] = {"inner": inner}
        for lang in langs:
            got = samples[(name, lang)]
            rounds = [statistics.median(t) for _, t, _ in got]
            spread = (max(rounds) - min(rounds)) / min(rounds) * 100 if len(rounds) > 1 else 0.0
            worst = max(worst, spread)
            every = [x for _, t, _ in got for x in t]
            peaks = [p for _, _, p in got if p is not None]
            results[name][lang] = {
                "seconds": statistics.median(every),
                "min": min(every),
                "rounds": rounds,
                "spread_percent": spread,
                "peak_bytes": int(statistics.median(peaks)) if peaks else None,
                "samples": [round(x, 6) for x in every],
            }
    published = json.loads((ROOT / "awfy" / "published.json").read_text(encoding="utf-8"))
    return {"iterations": config["iterations"], "rounds": args.awfy_rounds, "worst_spread_percent": worst,
            "published": published,
            "languages": {k: {"title": v[0], "version": v[1], "options": v[2]} for k, v in columns.items()},
            "results": results}


# ── The table ─────────────────────────────────────────────────────────────────────────────────

SYSTEM_TITLES = {"linux": "Linux", "macos": "macOS", "windows": "Windows"}


def mb(n):
    return f"{n / 1048576:.0f} MB" if n is not None else "–"


def kb(n):
    return f"{n / 1024:.0f} KB" if n is not None else "–"


def table(data):
    machine = data["machine"]
    lines = [f"## {SYSTEM_TITLES.get(machine['system'], machine['system'])}", ""]
    lines += overview_table(data)
    if "core" in data:
        lines += core_table(data["core"], data["margin_percent"])
    if "large" in data:
        lines += core_table(data["large"], data["margin_percent"], True)
    if "self" in data:
        lines += self_table(data["self"], data["margin_percent"])
    if "game" in data:
        lines += game_table(data["game"], data["margin_percent"])
    if "awfy" in data:
        lines += awfy_table(data["awfy"], data["margin_percent"])
    return "\n".join(lines)


def overview_table(data):
    """Every program of the suites that compare languages on one page: the time of Fly over the time
    of C, C++, Rust and Java, each measured on the same machine in the same run. The details are in
    the table of each suite."""
    others = [("c", "C"), ("cpp", "C++"), ("rust", "Rust"), ("java", "Java")]
    groups = [("core", "one data structure"), ("large", "several threads"), ("game", "Benchmarks Game")]
    rows = []
    wins = {key: [0, 0] for key, _ in others}
    for suite, group in groups:
        for name, res in data.get(suite, {}).get("results", {}).items():
            if "fly" not in res:
                continue
            fly = res["fly"]["seconds"]
            cells = []
            for key, _ in others:
                if key not in res:
                    cells.append("–")
                    continue
                ratio = fly / res[key]["seconds"]
                wins[key][1] += 1
                if ratio < 1.0:
                    wins[key][0] += 1
                cells.append(f"**{ratio:.2f}**" if ratio < 1.0 else f"{ratio:.2f}")
            rows.append(f"| {res.get('title', name)} | {group} | {fly:.2f} s | " + " | ".join(cells) + " |")
    if not rows:
        return []
    lines = ["### Fly against C, C++, Rust and Java", "",
             "The time of Fly divided by the time of each language, program by program: below 1 (in bold) Fly "
             "is faster. Every figure comes from the tables below, where the machines, the options and the "
             "programs are said; the suites run on different machines, so compare along a row.", "",
             "| Program | Suite | Fly | " + " | ".join(f"Fly ÷ {title}" for _, title in others) + " |",
             "|---|---|---:|" + "---:|" * len(others)]
    lines += rows
    lines.append("| **Fly is faster in** | | | " +
                 " | ".join(f"{w} of {n}" if n else "–" for w, n in (wins[key] for key, _ in others)) + " |")
    return lines + [""]


def machine_line(suite):
    m = suite["machine"]
    return f"{m['cpu']}, {m['cores']} cores, {m['platform']}; {m['date']}."


def rounds_line(suite, margin):
    return (f"Shortest of {suite['rounds']} rounds of {suite['runs']} runs; the shortest runs of two rounds "
            f"differ by {suite['worst_spread_percent']:.1f}% at most (margin {margin}%). Memory: median.")


def languages_table(languages):
    lines = ["| Language | Version | Options |", "|---|---|---|"]
    for info in languages.values():
        lines.append(f"| {info['title']} | {info['version']} | {info['options']} |")
    return lines + [""]


def core_table(data, margin, large=False):
    langs = list(data["languages"])
    titles = [data["languages"][lang]["title"] for lang in langs]
    lines = ["### Fly against other languages", "", machine_line(data), rounds_line(data, margin), ""]
    if large:
        lines = ["### Larger programs", "",
                 "Programs that do several things at once, on several threads: the time is the one of the "
                 "clock, with every core of the machine free to work.", "",
                 machine_line(data), rounds_line(data, margin), ""]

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
        lines += ["**Executable size**", "",
                  "| Program | " + " | ".join(data["languages"][lang]["title"] for lang in native) + " |",
                  "|---|" + "---:|" * len(native)]
        for case, res in data["results"].items():
            lines.append(f"| {case} | " + " | ".join(kb(res[lang]["size_bytes"]) for lang in native) + " |")
        lines.append("")
    lines += languages_table(data["languages"])
    lines += ["Every program printed the same line in every language:", ""]
    for case, res in data["results"].items():
        lines.append(f"- `{res['line']}`")
    lines.append("")
    return lines


def geomean(values):
    values = [v for v in values if v]
    if not values:
        return None
    product = 1.0
    for v in values:
        product *= v
    return product ** (1.0 / len(values))


def game_table(data, margin):
    langs = list(data["languages"])
    refs = [lang for lang in langs if lang != "fly"]
    names = {"c": "C", "cpp": "C++", "rust": "Rust", "java": "Java"}
    pub = data["published"]
    lines = ["### The Benchmarks Game", "",
             "The programs of [The Computer Language Benchmarks Game](" + pub["site"] + ") at the sizes of its "
             "published results: Fly beside the C, C++, Rust and Java programs of the Benchmarks Game that ran fastest "
             "there on one core, every output checked by its SHA-256." +
             (" Every program is bound to one core (`taskset`)." if data.get("pinned") else ""), "",
             machine_line(data), rounds_line(data, margin), ""]
    head = ["Program", "Size", "Fly"] + [data["languages"][r]["title"] for r in refs]
    head += [f"Fly ÷ {names[r]}" for r in refs] + ["Fly memory"]
    lines += ["| " + " | ".join(head) + " |", "|---|" + "---:|" * (len(head) - 1)]
    for res in data["results"].values():
        fly = res["fly"]["seconds"]
        row = [res["title"], res["size"], f"{fly:.2f} s"] + [f"{res[r]['seconds']:.2f} s" for r in refs]
        row += [f"{fly / res[r]['seconds']:.2f}" for r in refs] + [mb(res["fly"]["peak_bytes"])]
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    if refs and any("vectors" in res for res in data["results"].values()):
        native = [lang for lang in langs if lang != "java"]
        lines += ["**Vector instructions.** How many instructions of each executable work on several values at once: "
                  "arithmetic on two or four `double`, then shuffles of bytes. *By hand*: the source of the program "
                  "names the instructions (`_mm_…`), so it runs only on this family of processors; elsewhere the "
                  "compiler found them.", "",
                  "| Program | " + " | ".join(data["languages"][n]["title"] for n in native) + " |",
                  "|---|" + "---:|" * len(native)]
        for res in data["results"].values():
            cells = []
            for lang in native:
                v = res.get("vectors", {}).get(lang)
                cells.append("–" if v is None else f"{v['double']} + {v['shuffle']}" + (", by hand" if v["hand"] else ""))
            lines.append(f"| {res['title']} | " + " | ".join(cells) + " |")
        lines.append("")
    if refs:
        # The published C programs measure the machine: the same program, there and here.
        factors = []
        others = [r for r in refs if r != "c"]
        lines += ["**Against the published results.** The Benchmarks Game measures on " + pub["machine"] +
                  ". The C program of each row ran there and here: published CPU time ÷ time here is how much "
                  "slower that machine is, and Fly's time times that factor is an estimate of Fly there. "
                  "Programs that use several cores there are compared by their CPU time.", ""]
        head = ["Program", "C published", "C here", "Machine factor", "Fly here", "Fly estimated there"]
        head += [f"{names[r]} published" for r in others] + [f"Fly there ÷ {names[r]} there" for r in refs]
        lines += ["| " + " | ".join(head) + " |", "|---|---|" + "---:|" * 4 + "---|" * len(others) + "---:|" * len(refs)]
        for res in data["results"].values():
            ref = res["ref"]
            factor = ref["c"]["cpu"] / res["c"]["seconds"]
            factors.append(factor)
            fly_there = res["fly"]["seconds"] * factor
            said = {r: f"{ref[r]['program']}: {ref[r]['secs']:.2f} s (CPU {ref[r]['cpu']:.2f} s)" for r in refs}
            row = [res["title"], said["c"], f"{res['c']['seconds']:.2f} s", f"{factor:.2f}",
                   f"{res['fly']['seconds']:.2f} s", f"{fly_there:.2f} s"]
            row += [said[r] for r in others] + [f"{fly_there / ref[r]['cpu']:.2f}" for r in refs]
            lines.append("| " + " | ".join(row) + " |")
        lines += ["", f"Geometric mean of the machine factors: {geomean(factors):.2f}. Published results read on "
                  f"{pub['read']}.", ""]
    lines += languages_table(data["languages"])
    return lines


def awfy_table(data, margin):
    langs = list(data["languages"])
    java = "java" in langs
    pub = data["published"]
    lines = ["### Are We Fast Yet", "",
             "The benchmarks of [Are We Fast Yet](https://github.com/smarr/are-we-fast-yet), each run by its "
             "harness at the sizes of its configuration: the median time of one iteration, the result checked "
             "by the harness." + (" Fly beside the Java version, measured after warmup as the published results "
                                  "are." if java else ""), "",
             machine_line(data),
             f"Median of {data['rounds']} runs; the medians of two runs differ by {data['worst_spread_percent']:.1f}% "
             f"at most (margin {margin}%). Memory: median.", ""]
    head = "| Benchmark | Inner iterations | Fly per iteration |" + (" Java per iteration | Fly ÷ Java |" if java
                                                                    else "")
    head += " Crystal ÷ Java (published) | Node.js ÷ Java (published) | Fly memory |"
    lines += [head, "|---|---:|---:|" + ("---:|---:|" if java else "") + "---:|---:|---:|"]
    ratios = []
    for name, res in data["results"].items():
        fly = res["fly"]["seconds"]
        row = f"| {name} | {res['inner']} | {fly * 1000:.1f} ms |"
        if java:
            j = res["java"]["seconds"]
            ratios.append(fly / j)
            row += f" {j * 1000:.1f} ms | {fly / j:.2f} |"
        p = pub["benchmarks"][name]
        row += f" {p['Crystal']:.2f} | {p['Node.js']:.2f} | {mb(res['fly']['peak_bytes'])} |"
        lines.append(row)
    lines.append("")
    if java:
        g = pub["geomean"]
        lines += [f"**Against the published results.** Geometric mean over Java (Java = 1.00): Fly "
                  f"{geomean(ratios):.2f} here; published in 2016 ({pub['source']}, Java 1.8 at peak "
                  f"performance): " + ", ".join(f"{k} {v:.2f}" for k, v in g.items()) + ".", ""]
    lines += languages_table(data["languages"])
    return lines


def merge(folder, version):
    """The tables of every job under folder (one suite of one system each) joined: <system>.md and
    <system>.json for each system, and README.md with all of them."""
    folder = Path(folder)
    systems = {}
    for path in sorted(folder.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "machine" not in data:
            continue
        joined = systems.setdefault(data["machine"]["system"], {"machine": data["machine"],
                                                                "margin_percent": data["margin_percent"]})
        for suite in ("core", "large", "self", "game", "awfy"):
            if suite in data:
                joined[suite] = data[suite]
    if not systems:
        sys.exit(f"error: no table in {folder}")
    parts = []
    for name in ("linux", "macos", "windows"):
        if name in systems:
            text = table(systems[name])
            (folder / f"{name}.md").write_text(text, encoding="utf-8")
            (folder / f"{name}.json").write_text(json.dumps(systems[name], indent=2) + "\n", encoding="utf-8")
            parts.append(text)
    head = [f"# Fly {version} benchmarks", "",
            "Fly against other languages on four programs of its own and on its larger programs, and the "
            "programs of the Benchmarks Game and of Are We Fast Yet in Fly, on the GitHub runners of each "
            "system. The runners are shared machines: compare the columns of one table, not tables of "
            "different releases. Sources and method: "
            "[fly-lang/benchmarks](https://github.com/fly-lang/benchmarks).", ""]
    (folder / "README.md").write_text("\n".join(head) + "\n" + "\n".join(parts), encoding="utf-8")
    print(f"wrote {folder / 'README.md'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fly", help="the fly to measure")
    parser.add_argument("--fly-label", help="the column title of --fly (default: its version)")
    parser.add_argument("--cxx", help="the C++ compiler (default: g++, clang++ on macOS, cl on Windows)")
    parser.add_argument("--java", default="java")
    parser.add_argument("--javac", default="javac")
    parser.add_argument("--python", help="the Python to measure (default: this one)")
    parser.add_argument("--go", default="go")
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--swiftc", default="swiftc")
    parser.add_argument("--languages", nargs="+", default=LANGUAGES, choices=LANGUAGES)
    parser.add_argument("--cases", nargs="+", default=CASES, choices=CASES)
    parser.add_argument("--suites", nargs="+", default=["core", "large", "game", "awfy"],
                        choices=["core", "large", "self", "game", "awfy"],
                        help="core: four programs in every language; large: the larger programs in Fly, C++, "
                             "Rust, Go and Java; self: Fly building and testing itself (needs --fly-source); "
                             "game: the Benchmarks Game in Fly; awfy: Are We Fast Yet in Fly")
    parser.add_argument("--fly-source", help="self: a checkout of fly-lang/fly at the commit of --fly, after "
                                             "its stage 0 (ci/linux/stage0.sh, ci/windows/stage0.ps1)")
    parser.add_argument("--self-rounds", type=int, default=2, help="runs of the self suite (default 2)")
    parser.add_argument("--awfy-rounds", type=int, default=2, help="runs of the awfy harness (default 2)")
    parser.add_argument("--no-references", action="store_true",
                        help="game and awfy: measure Fly alone, without the C and Java programs")
    parser.add_argument("--game-runs", type=int, default=2, help="runs per round of the game suite (default 2)")
    parser.add_argument("--game-rounds", type=int, default=2, help="rounds of the game suite (default 2)")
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
        wanted = "core" in args.suites or ("large" in args.suites and lang in LARGE_LANGUAGES)
        if wanted and lang in args.languages and not shutil.which(tool):
            sys.exit(f"error: {tool} is not on PATH (--languages leaves {lang} out)")
    if "self" in args.suites and not args.fly_source:
        sys.exit("error: the self suite needs --fly-source")
    measure(args)


if __name__ == "__main__":
    main()
