"""Compare the Day 3 Part 2 interpreter and JIT with the corresponding LuaJIT modes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run

from benchmark_part2 import DAY, SEED, count_with_bits, count_with_diagonals, grid
from benchmark import interpreted_command, stdin_to_answer, timed_run


REFERENCES = {
    "Mech interpreted": "LuaJIT -joff",
    "Mech hosted JIT": "LuaJIT -jon",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("mech", "jit", "luajit", "samples"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--size", type=int, action="append", help="square side length, repeatable")
    parser.add_argument("--puzzle", type=Path)
    parser.add_argument("--rounds", type=int, default=100)
    parser.add_argument("--large-rounds", type=int, default=3,
                        help="per-size cap from 90,000 cells")
    args = parser.parse_args()
    sizes = list(dict.fromkeys(args.size or (5, 10, 32, 64, 100, 316)))
    if min(sizes) <= 0 or min(args.rounds, args.large_rounds) <= 0:
        parser.error("sizes and rounds must be positive")

    source, config, lua = (DAY / name for name in ("part2.mec", "run.mcfg", "raw_part2.lua"))
    commands = {
        "LuaJIT -joff": [args.luajit.resolve(), "-joff", lua],
        "Mech interpreted": interpreted_command(args.mech, source, config),
        "LuaJIT -jon": [args.luajit.resolve(), "-jon", lua],
        "Mech hosted JIT": [args.jit.resolve(), source, config],
    }
    commands = {name: list(map(str, command)) for name, command in commands.items()}

    fixtures = {f"{size}×{size}": grid(size) for size in sizes}
    if args.puzzle:
        fixtures["puzzle"] = args.puzzle.read_bytes()
    cases = {}
    for label, payload in fixtures.items():
        rows = payload.splitlines()
        count = count_with_diagonals(rows) if label == "puzzle" else count_with_bits(rows)
        rounds, warmups = args.rounds, 5
        if sum(map(len, rows)) >= 90_000:
            rounds, warmups = min(rounds, args.large_rounds), 1
        cases[label] = (payload, str(count).encode(), rounds, warmups)
        print(f"{label}: {count:,} squares", flush=True)

    # Verify plateaus, a genuinely rotated square, ragged rows, CRLF, and EOF
    # with and without a final newline using the same executables as the timings.
    examples = {
        b"": 0,
        b"#\n": 0,
        b"..#..\n.....\n#...#\n.....\n..#..": 1,
        b"##\r\n#\r\n##\r\n": 0,
        b"#######\n" * 7: 196,
    }
    checks = [*examples.items(), *((p, int(x)) for p, x, _, _ in cases.values())]
    for command in commands.values():
        for payload, expected in checks:
            result = run(command, input=payload, capture_output=True, check=True, timeout=30)
            if result.stdout != f"{expected}\n".encode() or result.stderr:
                raise RuntimeError(f"{command} produced an incorrect result: {result}")

    rng = Random(SEED)
    paths = {Path(command[0]) for command in commands.values()}
    paths.update((source, config, lua, Path(__file__).resolve(),
                  DAY / "benchmark_part2.py", DAY.parent / "day-01" / "benchmark.py"))
    report = {
        "platform": platform.platform(),
        "seed": SEED,
        "commands": commands,
        "references": REFERENCES,
        "sha256": {str(path): sha256(path.read_bytes()).hexdigest() for path in sorted(paths)},
        "inputs": {label: {"bytes": len(data), "sha256": sha256(data).hexdigest(),
                           "squares": int(answer), "rounds": rounds, "warmups": warmups}
                   for label, (data, answer, rounds, warmups) in cases.items()},
        "windows": {},
    }
    for window, measure in (("launch_to_exit", timed_run), ("stdin_to_answer", stdin_to_answer)):
        samples = {label: {name: [] for name in commands} for label in cases}
        for i in range(-max(case[3] for case in cases.values()), args.rounds):
            order = [label for label in cases if -cases[label][3] <= i < cases[label][2]]
            rng.shuffle(order)
            for label in order:
                payload, answer, _, _ = cases[label]
                arms = list(commands)
                rng.shuffle(arms)
                for name in arms:
                    elapsed = measure(commands[name], payload, answer)
                    if i >= 0:
                        samples[label][name].append(elapsed)
        print(f"\n{window}")
        print("| Grid | LuaJIT -joff (ms) | Mech interpreted (ms) | × -joff | "
              "LuaJIT -jon (ms) | Mech hosted JIT (ms) | × -jon |")
        print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        summary = {}
        for label, times in samples.items():
            medians = {name: median(values) for name, values in times.items()}
            ratios = {name: medians[name] / medians[ref] for name, ref in REFERENCES.items()}
            summary[label] = {
                "median_ms": medians,
                "median_ratio": ratios,
                "paired_median_ratio": {
                    name: median(a / b for a, b in zip(times[name], times[ref], strict=True))
                    for name, ref in REFERENCES.items()
                },
            }
            row = [label]
            for name, ref in REFERENCES.items():
                row.extend((f"{medians[ref]:.3f}", f"{medians[name]:.3f}", f"{ratios[name]:.2f}×"))
            print("| " + " | ".join(row) + " |")
        report["windows"][window] = {"summary": summary, "samples_ms": samples}
        args.samples.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
