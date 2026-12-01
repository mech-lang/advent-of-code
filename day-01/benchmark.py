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
    first_key = -(distinct // 2)
    keys = list(range(first_key, first_key + distinct))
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
            raise ComparisonLimit(f"{required:,} units required, {allowed:,} allowed")
        raise RuntimeError(f"{command} exited {result.returncode}\n{error}")
    if result.stdout.splitlines()[-1:] != [expected]:
        raise RuntimeError(f"{command} expected {expected!r}, got {result.stdout!r}")
    return elapsed_ms


def benchmark(commands, cases, rounds):
    workloads = {case: workload(*case) for case in cases}
    samples = {}
    rejected = {}
    for case, (payload, expected) in workloads.items():
        for name, command in commands.items():
            key = (case, name)
            try:
                for _ in range(3):
                    timed_run(command, payload, expected)
            except ComparisonLimit as error:
                if not name.startswith("Mech") or not name.endswith("interpreted"):
                    raise
                rejected[key] = error
            else:
                samples[key] = []

    random = Random(2026)
    order = list(samples)
    for _ in range(rounds):
        random.shuffle(order)
        for case, name in order:
            payload, expected = workloads[case]
            samples[(case, name)].append(timed_run(commands[name], payload, expected))

    for case, (payload, expected) in workloads.items():
        entries, distinct = case
        print(f"\n## {entries:,} entries across {distinct} distinct integers\n")
        print(f"Input size {len(payload):,} bytes. Expected answer `{expected.decode()}`.\n")
        print("| Implementation | Median (ms) | Middle 50% (ms) | Outcome |")
        print("| --- | ---: | ---: | --- |")
        for name in commands:
            key = (case, name)
            if key in rejected:
                print(f"| {name} | **Rejected** | — | Resident comparison-work budget. {rejected[key]} |")
            else:
                times = samples[key]
                first, _, third = quantiles(times, method="inclusive")
                print(f"| {name} | {median(times):.3f} | {first:.3f}–{third:.3f} | Completed |")


def main():
    parser = argparse.ArgumentParser(description="Time Day 1 CLI processes and check each result.")
    parser.add_argument("--mech", type=Path, help="path to a release Mech CLI for interpreted runs")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--aot-only", action="store_true", help="benchmark the Mech AOT and Rust executables")
    modes.add_argument("--scale", action="store_true", help="scale Rust and Mech library AOT to one million entries")
    parser.add_argument(
        "--aot-dir", type=Path, default=BINARIES,
        help="directory containing the raw and library AOT executables",
    )
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    if args.rounds < 4:
        parser.error("--rounds must be at least 4")
    include_interpreters = not (args.aot_only or args.scale)
    if include_interpreters and args.mech is None:
        parser.error("--mech is required for interpreted runs")

    commands = {"Rust release": [BINARIES / "rust"]}
    if include_interpreters:
        interpreted = [args.mech.resolve(), "run", "--config", DAY / "run.mcfg", "--deny-default-capabilities"]
        commands.update({
            "LuaJIT interpreter (-joff)": ["luajit", "-joff", DAY / "lua.lua"],
            "LuaJIT with JIT (-jon)": ["luajit", "-jon", DAY / "lua.lua"],
            "Mech raw interpreted": [*interpreted, DAY / "raw.mec"],
            "Mech library interpreted": [*interpreted, DAY / "library.mec"],
        })
    launch = [DAY / "launch.json", "-", "--"]
    aot = args.aot_dir.resolve()
    if args.scale:
        cases = ((1000, 120), (10000, 120), (100000, 120), (1000000, 120))
    else:
        cases = ((100, 12), (1000, 120))
        commands["Mech raw AOT"] = [aot / "raw", *launch]
    commands["Mech library AOT"] = [aot / "library", *launch]
    benchmark(commands, cases, args.rounds)


if __name__ == "__main__":
    main()
