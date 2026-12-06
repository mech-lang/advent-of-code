"""Measure the Day 3 rotated-square solvers on identical input."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run
from tempfile import TemporaryDirectory
import sys

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "day-01"))
from benchmark import stdin_to_answer, timed_run
from benchmark_part1 import SEED, SIZES

TREE = ord("#")


def grid(size):
    rng = Random(SEED + size)
    rows = [b"#" * size for _ in range(size)] if size == 5 else [
        bytes(rng.choices(b".#", weights=(3, 2), k=size)) for _ in range(size)
    ]
    return b"\n".join(rows) + b"\n"


def count_with_diagonals(rows):
    points = {(y, x) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == TREE}
    count = 0
    for y, x in points:
        for v, u in points:
            if (y, x) >= (v, u) or (y + x - v - u) % 2:
                continue
            if ((y + v + u - x) // 2, (x + u + y - v) // 2) in points and (
                (y + v + x - u) // 2, (x + u + v - y) // 2
            ) in points:
                count += 1
    assert count % 2 == 0
    return count // 2


def count_with_bits(rows):
    # Python integers provide independent, whole-row shifts. The reference
    # requires no word boundaries or carry planes.
    packed = [sum(1 << x for x, cell in enumerate(row) if cell == TREE) for row in rows]
    limit = min(len(packed), max(map(len, rows), default=0))
    aligned = [[row >> shift for row in packed] for shift in range(limit)]
    count = 0
    for span in range(1, limit):
        right = aligned[span]
        for down in range(span):
            across = span - down
            count += sum(
                (a & b & c & d).bit_count()
                for a, b, c, d in zip(
                    aligned[down],
                    right[down:],
                    packed[across:],
                    aligned[across][span:],
                )
            )
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    baselines = parser.add_mutually_exclusive_group(required=True)
    baselines.add_argument("--rust", type=Path)
    baselines.add_argument("--managed", type=Path)
    parser.add_argument("--thin", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--launch", type=Path, default=DAY / "launch.json",
                        help="managed AOT capability and resource policy")
    parser.add_argument("--size", type=int, action="append", help="length of one side, repeatable")
    parser.add_argument("--puzzle", type=Path, help="optional additional input")
    parser.add_argument("--rounds", type=int, default=500)
    parser.add_argument("--large-rounds", type=int, default=24, help="per-size cap for million-cell grids (default 24)")
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.size or SIZES))
    if min(sizes) < 1 or args.rounds < 1 or (args.large_rounds is not None and args.large_rounds < 1):
        parser.error("sizes and rounds must be positive")
    fixtures = {f"{size}×{size}": grid(size) for size in sizes}
    if args.puzzle:
        fixtures["puzzle"] = args.puzzle.read_bytes()

    thin = [str(args.thin.resolve())]
    if args.managed:
        reference, measured = "Mech thin AOT", "Mech managed AOT"
        managed = [str(args.managed.resolve()), str(args.launch.resolve()), "-", "--"]
        commands = {reference: thin, measured: managed}
        # Check the linked executable's actual selected kernel separately from
        # timings, so a fallback run cannot be mistaken for management overhead.
        with TemporaryDirectory() as directory:
            receipt = Path(directory) / "managed-report.json"
            verify = [*managed[:2], str(receipt), "--"]
            result = run(verify, input=b"##\n##\n", capture_output=True, check=True, timeout=30)
            metadata = json.loads(receipt.read_text())
            if (result.stdout != b"1\n" or result.stderr or not metadata["native_aot"]
                    or metadata["native_packed_grid_word_tests"] != 1):
                raise RuntimeError("managed executable did not select the same packed kernel")
    else:
        reference, measured = "Rust", "Mech thin AOT"
        commands = {reference: [str(args.rust.resolve())], measured: thin}
    warmups = 5
    rng = Random(SEED)
    cases = {}
    for label, payload in fixtures.items():
        rows = payload.splitlines()
        cells = sum(map(len, rows))
        count = count_with_diagonals(rows) if label == "puzzle" else count_with_bits(rows)
        expected = str(count).encode()
        rounds = args.rounds
        if args.large_rounds and label != "puzzle" and cells >= 1_000_000:
            rounds = min(rounds, args.large_rounds)
        cases[label] = (payload, expected, rounds)
        for command in commands.values():
            result = run(command, input=payload, capture_output=True, check=True, timeout=30)
            if result.stdout != expected + b"\n" or result.stderr:
                raise RuntimeError(f"{command} produced an incorrect result for {label}: {result}")
        print(f"{label}: {count:,} squares", flush=True)

    paths = [Path(command[0]) for command in commands.values()]
    paths += [DAY / "part2.mec", DAY / "run.mcfg", Path(__file__).resolve(),
              DAY.parent / "day-01" / "benchmark.py"]
    paths.append(args.launch.resolve() if args.managed else DAY / "raw_part2.rs")
    report = {
        "platform": platform.platform(),
        "seed": SEED,
        "warmups": warmups,
        "commands": commands,
        "reference": reference,
        "sha256": {str(path): sha256(path.read_bytes()).hexdigest() for path in paths},
        "inputs": {label: {"bytes": len(payload), "sha256": sha256(payload).hexdigest(),
                           "squares": int(answer), "rounds": rounds}
                   for label, (payload, answer, rounds) in cases.items()},
        "windows": {},
    }
    for window, measure in (("launch_to_exit", timed_run), ("stdin_to_answer", stdin_to_answer)):
        samples = {label: {name: [] for name in commands} for label in cases}
        for i in range(-warmups, args.rounds):
            order = [label for label in cases if i < cases[label][2]]
            rng.shuffle(order)
            for label in order:
                payload, answer, _ = cases[label]
                arms = list(commands)
                rng.shuffle(arms)
                for name in arms:
                    elapsed = measure(commands[name], payload, answer)
                    if i >= 0:
                        samples[label][name].append(elapsed)
            if order and i >= 0 and (i + 1) % 100 == 0:
                print(f"{window} {i + 1}/{args.rounds}", flush=True)
        print(f"\n{window}")
        print(f"| Grid | {reference} (ms) | {measured} (ms) | Time ratio | Paired Δ (ms) |")
        print("| --- | ---: | ---: | ---: | ---: |")
        summary = {}
        for label, times in samples.items():
            base, change = (times[name] for name in commands)
            r, m = median(base), median(change)
            summary[label] = {
                "median_ms": {reference: r, measured: m},
                "median_ratio": m / r,
                "paired_median_ratio": median(a / b for a, b in zip(change, base, strict=True)),
                "paired_median_difference_ms": median(a - b for a, b in zip(change, base, strict=True)),
            }
            delta = summary[label]["paired_median_difference_ms"]
            print(f"| {label} | {r:.3f} | {m:.3f} | {m/r:.3f}× | {delta:+.3f} |")
        report["windows"][window] = {"summary": summary, "samples_ms": samples}
        args.samples.write_text(json.dumps(report, indent=2) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
