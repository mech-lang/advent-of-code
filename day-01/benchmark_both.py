"""Measure the raw two-output solver against two-output Rust and LuaJIT."""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from math import prod
from pathlib import Path
import platform
from random import Random
from shutil import which
from statistics import median

from benchmark import DAY, ROOT, interpreted_command, stdin_to_answer, timed_run, workload


def solve_fixture(payload):
    counts = Counter(map(int, payload.splitlines()))
    ranked = sorted(counts, key=lambda k: (-counts[k], k))
    if len(ranked) < 3:
        raise ValueError("need at least three distinct IDs")
    return f"{prod(ranked[:3])}\n{prod(ranked[:-4:-1])}".encode()


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ["mech", "jit", "managed", "thin", "rust", "input", "samples"]:
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--case", nargs=2, type=int, action="append",
                        metavar=("IDS", "DISTINCT"),
                        help="generated workload to measure alongside the puzzle (repeatable)")
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("rounds must be positive")
    lua = which("luajit")
    if not lua:
        parser.error("LuaJIT is required")
    source = DAY / "both.mec"
    commands = {
        "rust": [args.rust.resolve()],
        "managed": [args.managed.resolve(), DAY / "launch.json", "-", "--"],
        "thin": [args.thin.resolve()],
        "lua-on": [Path(lua), "-jon", DAY / "raw.lua", "--both-parts"],
        "jit": [args.jit.resolve(), source, DAY / "run.mcfg"],
        "lua-off": [Path(lua), "-joff", DAY / "raw.lua", "--both-parts"],
        "interpreter": interpreted_command(args.mech, source),
    }
    sizes = args.case or [(10, 4), (100, 4), (1000, 4), (100, 12),
                          (1000, 120), (10000, 120), (100000, 120)]
    if any(distinct < 3 or entries < distinct for entries, distinct in sizes):
        parser.error("each case requires at least three distinct IDs and as many total IDs")
    inputs = {f"{n}/{k}": workload(n, k)[0] for n, k in sizes}
    inputs["puzzle"] = args.input.read_bytes()
    expected = {case: solve_fixture(payload) for case, payload in inputs.items()}
    files = {arg for cmd in commands.values() for arg in cmd if isinstance(arg, Path)}
    files.update([Path(__file__).resolve(), DAY / "benchmark.py", DAY / "raw.rs"])
    result = {
        "platform": platform.platform(), "rounds": args.rounds, "seed": 20261202,
        "commands": {name: list(map(str, cmd)) for name, cmd in commands.items()},
        "sha256": {str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p): digest(p)
                   for p in sorted(files)},
        "inputs": {case: {"bytes": len(payload), "ids": len(payload.splitlines()),
                          "distinct": len(set(map(int, payload.splitlines()))),
                          "sha256": sha256(payload).hexdigest(),
                          "answers": expected[case].decode().splitlines()}
                   for case, payload in inputs.items()},
        "milliseconds": {},
    }
    rng = Random(result["seed"])
    for window, measure in [("launch_to_exit", timed_run), ("stdin_to_second_line", stdin_to_answer)]:
        samples = {case: {name: [] for name in commands} for case in inputs}
        for case, payload in inputs.items():
            for command in commands.values():
                measure(command, payload, expected[case])
        for _ in range(args.rounds):
            cases = list(inputs)
            rng.shuffle(cases)
            for case in cases:
                names = list(commands)
                rng.shuffle(names)
                for name in names:
                    elapsed = measure(commands[name], inputs[case], expected[case])
                    samples[case][name].append(elapsed)
        result["milliseconds"][window] = samples
        print(window, flush=True)
        for case, timings in samples.items():
            print(case, {name: round(median(times), 3) for name, times in timings.items()}, flush=True)
    args.samples.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()

