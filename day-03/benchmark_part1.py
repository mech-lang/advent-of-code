"""Compare standalone Day 3 executables on identical, verified grids."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run
import sys

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "day-01"))
from benchmark import stdin_to_answer, timed_run

SEED = 20261203
SIZES = (5, 10, 32, 64, 100, 316, 1000)


def fixture(size):
    rng = Random(SEED + size)
    rows = [b"#" * size for _ in range(size)] if size == 5 else [
        bytes(rng.choices(b".#", weights=(3, 2), k=size)) for _ in range(size)
    ]
    packed = [int.from_bytes(bytes(cell == ord("#") for cell in row), "little")
              for row in rows]
    expected = 0
    for side in range(1, size):
        for upper in range(size - side):
            shared = packed[upper] & packed[upper + side]
            expected += (shared & (shared >> (8 * side))).bit_count()
    return b"\n".join(rows) + b"\n", str(expected).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("rust", "thin", "samples"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--size", type=int, action="append", help="length of one side, repeatable")
    parser.add_argument("--rounds", type=int, default=500)
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.size or SIZES))
    if min(sizes) < 1 or args.rounds < 1:
        parser.error("side lengths and rounds must be positive")
    commands = {"Rust": [str(args.rust.resolve())], "Mech thin AOT": [str(args.thin.resolve())]}
    warmups = 5
    rng = Random(SEED)
    cases = {size: fixture(size) for size in sizes}
    for size, (payload, expected) in cases.items():
        for command in commands.values():
            result = run(command, input=payload, capture_output=True, check=True)
            if result.stdout != expected + b"\n" or result.stderr:
                raise RuntimeError(f"{command} produced an incorrect result for {size}×{size}: {result}")
    report = {
        "platform": platform.platform(),
        "seed": SEED,
        "rounds": args.rounds,
        "warmups": warmups,
        "commands": commands,
        "sha256": {str(path): sha256(path.read_bytes()).hexdigest() for path in (
            Path(commands["Rust"][0]), Path(commands["Mech thin AOT"][0]),
            DAY / "raw.rs", DAY / "part1.mec", DAY / "run.mcfg",
            Path(__file__).resolve(), DAY.parent / "day-01" / "benchmark.py",
        )},
        "inputs": {size: {"cells": size ** 2, "bytes": len(payload),
                          "sha256": sha256(payload).hexdigest(), "squares": int(answer)}
                   for size, (payload, answer) in cases.items()},
        "windows": {},
    }
    for window, measure in (("launch_to_exit", timed_run), ("stdin_to_answer", stdin_to_answer)):
        samples = {size: {name: [] for name in commands} for size in sizes}
        for i in range(-warmups, args.rounds):
            order = sizes[:]
            rng.shuffle(order)
            for size in order:
                arms = list(commands)
                rng.shuffle(arms)
                for name in arms:
                    elapsed = measure(commands[name], *cases[size])
                    if i >= 0:
                        samples[size][name].append(elapsed)
            if i >= 0 and (i + 1) % 100 == 0:
                print(f"{window} {i + 1}/{args.rounds}", flush=True)
        summary = {}
        print(f"\n{window}")
        print("| Grid | Squares | Rust (ms) | Mech (ms) | Mech × Rust |")
        print("| --- | ---: | ---: | ---: | ---: |")
        for size in sizes:
            rust, mech = (samples[size][name] for name in commands)
            r, m = median(rust), median(mech)
            summary[size] = {
                "median_ms": {"Rust": r, "Mech thin AOT": m},
                "median_ratio": m / r,
                "paired_median_ratio": median(a/b for a, b in zip(mech, rust, strict=True)),
            }
            answer = int(cases[size][1])
            print(f"| {size:,}×{size:,} | {answer:,} | {r:.3f} | {m:.3f} | {m/r:.3f}× |")
        report["windows"][window] = {"summary": summary, "samples_ms": samples}
        args.samples.write_text(json.dumps(report, indent=2) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
