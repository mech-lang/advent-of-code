"""Time the Day 2 solver and references on identical generated programs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from shutil import which
from statistics import median
import sys

DAY = Path(__file__).resolve().parent
sys.path.insert(0, str(DAY.parent / "day-01"))
from benchmark import interpreted_command, stdin_to_answer, timed_run

COLORS = "roygbv"
SEED = 20261202
REFERENCES = {
    "Mech thin AOT": "Rust",
    "Mech managed AOT": "Rust",
    "Mech JIT": "LuaJIT -jon",
    "Mech interpreter": "LuaJIT -joff",
}


def fixture(length):
    program = "".join(Random(SEED).choices(COLORS, k=length))
    current = 0
    distance = 0
    for color in program:
        next_offset = COLORS.index(color)
        distance += (next_offset - current) % len(COLORS) or len(COLORS)
        current = next_offset
    return (program + "\n").encode(), str(distance).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("mech", "jit", "managed", "rust", "samples"):
        parser.add_argument("--" + flag, required=True, type=Path)
    parser.add_argument("--thin", type=Path)
    parser.add_argument("--length", type=int, action="append", help="synthetic program length, repeatable (default 10)")
    parser.add_argument("--rounds", type=int, default=40)
    args = parser.parse_args()
    lengths = list(dict.fromkeys(args.length or [10]))
    if args.rounds < 1 or min(lengths) < 1:
        parser.error("rounds and instruction counts must be positive")
    luajit = which("luajit")
    if not luajit:
        parser.error("LuaJIT is required")

    program = DAY / "part1.mec"
    config = DAY / "run.mcfg"
    commands = {
        "Rust": [args.rust.resolve()],
        "Mech managed AOT": [args.managed.resolve(), DAY / "launch.json", "-", "--"],
        "LuaJIT -jon": [luajit, "-jon", DAY / "raw.lua"],
        "Mech JIT": [args.jit.resolve(), program, config],
        "LuaJIT -joff": [luajit, "-joff", DAY / "raw.lua"],
        "Mech interpreter": interpreted_command(args.mech, program, config),
    }
    if args.thin:
        commands["Mech thin AOT"] = [args.thin.resolve()]
    fixtures = {length: fixture(length) for length in lengths}
    assert fixture(10)[0] == (DAY / "ten.txt").read_bytes()

    warmups = 2
    rng = Random(SEED)
    results = {}
    for window, measure in [("launch_to_exit", timed_run), ("stdin_to_answer", stdin_to_answer)]:
        samples = {length: {name: [] for name in commands} for length in lengths}
        runs = [(length, name) for length in lengths for name in commands]
        for index in range(warmups + args.rounds):
            rng.shuffle(runs)
            for length, name in runs:
                payload, expected = fixtures[length]
                elapsed = measure(commands[name], payload, expected)
                if index >= warmups:
                    samples[length][name].append(elapsed)
        results[window] = samples
        print(window)
        for length in lengths:
            medians = {name: median(values) for name, values in samples[length].items()}
            print(f"{length} instructions")
            for name, elapsed in medians.items():
                ref = REFERENCES.get(name)
                multiple = f" ({elapsed / medians[ref]:.2f}x {ref})" if ref else ""
                print(f"{name:20} {elapsed:.3f} ms{multiple}")

    paths = {Path(command[0]) for command in commands.values()}
    paths.update([program, config, DAY / "launch.json", DAY / "raw.rs", DAY / "raw.lua"])
    report = {
        "seed": SEED,
        "rounds": args.rounds,
        "warmups": warmups,
        "commands": {name: list(map(str, command)) for name, command in commands.items()},
        "sha256": {str(path): sha256(path.read_bytes()).hexdigest() for path in sorted(paths)},
        "inputs": {length: {"sha256": sha256(payload).hexdigest(), "distance": int(answer)}
                   for length, (payload, answer) in fixtures.items()},
        "milliseconds": results,
    }
    args.samples.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
