import argparse
import re
from collections import Counter
from math import prod
from pathlib import Path
from random import Random
from statistics import median, quantiles
from subprocess import run
from time import perf_counter_ns


DAY = Path(__file__).resolve().parent
ROOT = DAY.parent
BINARIES = ROOT / "target" / "day-01" / "bench"


class ComparisonLimit(Exception):
    pass


def workload(entries, distinct):
    keys = list(range(-(distinct // 2), distinct // 2))
    random = Random(2026)
    numbers = keys + [random.choice(keys) for _ in range(entries - distinct)]
    counts = sorted(Counter(numbers).values(), reverse=True)
    payload = ("\n".join(map(str, numbers)) + "\n").encode()
    return payload, str(prod(counts[:3])).encode()


def timed_run(command, payload, expected):
    start = perf_counter_ns()
    result = run(command, cwd=ROOT, input=payload, capture_output=True, timeout=30)
    elapsed_ms = (perf_counter_ns() - start) / 1_000_000
    if result.returncode:
        error = result.stderr.decode(errors="replace")
        limit = re.search(r"dimension: ComparisonWork, required: (\d+), limit: (\d+)", error)
        if limit:
            required, allowed = map(int, limit.groups())
            raise ComparisonLimit(f"comparison work {required:,}, budget {allowed:,}")
        raise RuntimeError(f"{command} exited {result.returncode}\n{error}")
    if result.stdout.splitlines()[-1:] != [expected]:
        raise RuntimeError(f"{command} expected {expected!r}, got {result.stdout!r}")
    return elapsed_ms


def benchmark(commands, entries, distinct, rounds):
    payload, expected = workload(entries, distinct)
    samples = {}
    rejected = {}
    for name, command in commands.items():
        try:
            for _ in range(3):
                timed_run(command, payload, expected)
        except ComparisonLimit as error:
            if not name.startswith("Mech") or not name.endswith("interpreted"):
                raise
            rejected[name] = error
        else:
            samples[name] = []

    random = Random(2026)
    order = list(samples)
    for _ in range(rounds):
        random.shuffle(order)
        for name in order:
            samples[name].append(timed_run(commands[name], payload, expected))

    print(f"\n## {entries:,} entries across {distinct} distinct integers\n")
    print(f"Expected answer `{expected.decode()}`.\n")
    print("| Implementation | Median (ms) | Middle 50% (ms) |")
    print("| --- | ---: | ---: |")
    for name in commands:
        if name in rejected:
            print(f"| {name} | — | — |")
        else:
            times = samples[name]
            first, _, third = quantiles(times, method="inclusive")
            print(f"| {name} | {median(times):.3f} | {first:.3f}–{third:.3f} |")
    for name, error in rejected.items():
        print(f"\n{name} was rejected with {error}.")


def main():
    parser = argparse.ArgumentParser(description="Time Day 1 CLI processes and check each result.")
    parser.add_argument("--mech", type=Path, required=True, help="path to a release Mech CLI")
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    if args.rounds < 4:
        parser.error("--rounds must be at least 4")

    interpreted = [args.mech.resolve(), "run", "--config", DAY / "run.mcfg", "--deny-default-capabilities"]
    launch = [DAY / "launch.json", "-", "--"]
    commands = {
        "Rust release": [BINARIES / "rust"],
        "LuaJIT interpreter (-joff)": ["luajit", "-joff", DAY / "lua.lua"],
        "LuaJIT with JIT (-jon)": ["luajit", "-jon", DAY / "lua.lua"],
        "Mech raw interpreted": [*interpreted, DAY / "raw.mec"],
        "Mech library interpreted": [*interpreted, DAY / "library.mec"],
        "Mech raw AOT": [BINARIES / "raw", *launch],
        "Mech library AOT": [BINARIES / "library", *launch],
    }
    for entries, distinct in ((100, 12), (1000, 120)):
        benchmark(commands, entries, distinct, args.rounds)


if __name__ == "__main__":
    main()
