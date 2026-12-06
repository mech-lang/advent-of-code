"""Compare Day 5 executables that read stdin and print both answers."""

import argparse
from hashlib import file_digest, sha256
import importlib.util
import json
from pathlib import Path
import platform
import random
from statistics import median


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--answers", nargs=2, type=int, metavar=("PART1", "PART2"), required=True)
    parser.add_argument("--program", nargs=2, metavar=("NAME", "EXECUTABLE"), action="append", required=True)
    parser.add_argument("--rounds", type=int, default=81)
    parser.add_argument("--samples", type=Path)
    args = parser.parse_args()
    programs = {name: Path(executable).resolve() for name, executable in args.program}
    if len(programs) != len(args.program) or len(programs) < 2 or args.rounds < 1:
        parser.error("supply at least two distinct program names and a positive number of rounds")

    advent = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("aoc_timing", advent / "day-01/benchmark.py")
    timing = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(timing)

    payload = args.input.read_bytes()
    expected = "\n".join(map(str, args.answers)).encode()
    warmups = 5
    rng = random.Random(20261205)
    names = list(programs)
    report = {
        "platform": platform.platform(),
        "rounds": args.rounds,
        "warmups": warmups,
        "shuffle_seed": 20261205,
        "input_bytes": len(payload),
        "input_sha256": sha256(payload).hexdigest(),
        "answers": args.answers,
        "program_sha256": {},
        "samples_ms": {},
    }

    for name, path in programs.items():
        with path.open("rb") as executable:
            report["program_sha256"][name] = file_digest(executable, "sha256").hexdigest()

    for window, measure in (("launch-to-exit", timing.timed_run),
                            ("stdin-to-answer", timing.stdin_to_answer)):
        samples = {name: [] for name in programs}
        for trial in range(-warmups, args.rounds):
            rng.shuffle(names)
            for name in names:
                elapsed = measure([programs[name]], payload, expected)
                if trial >= 0:
                    samples[name].append(elapsed)
        report["samples_ms"][window] = samples

    print("| Program | Launch to exit (ms) | Stdin to both answers (ms) |")
    print("| --- | ---: | ---: |")
    for name in programs:
        launch = median(report["samples_ms"]["launch-to-exit"][name])
        stdin = median(report["samples_ms"]["stdin-to-answer"][name])
        print(f"| {name} | {launch:.3f} | {stdin:.3f} |")

    if args.samples:
        args.samples.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
