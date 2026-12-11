"""Time the same two answers from raw input. See README.md for driver contracts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
from subprocess import run

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("expected", nargs=2)
    ap.add_argument("--program", nargs=4, action="append", required=True,
                    metavar=("NAME", "CLI", "PROBE", "BATCH"))
    ap.add_argument("--rounds", type=int, default=31)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    harness = run_path(str(args.root / "day-01/benchmark.py"))
    windows = {"stdin": harness["stdin_to_answer"], "launch": harness["timed_run"]}
    rng = Random(20261211)
    result = {"rounds": args.rounds, "units": "microseconds", "cases": {}}
    programs = {key: ([Path(cli).resolve(strict=True)], Path(probe).resolve(strict=True), int(n))
                for key, cli, probe, n in args.program}
    if args.rounds < 1 or len(programs) != len(args.program):
        ap.error("Use a positive round count and unique names")
    for case, path, expected in [
        ("example", args.root / "day-11/example.txt", b"3545\n40"),
        ("puzzle", args.input, "\n".join(args.expected).encode()),
    ]:
        data = path.read_bytes()
        samples = {}
        for key, (command, probe, batch) in programs.items():
            if batch < 1:
                ap.error("Batch size must be positive")
            check = run(command, input=data, capture_output=True, timeout=30, check=True)
            if check.stdout != expected + b"\n" or check.stderr:
                raise ValueError((key, case, check))
            samples[key] = {"preloaded": [], "stdin": [], "launch": []}
        result["cases"][case] = {"bytes": len(data), "sha256": sha256(data).hexdigest(),
                                 "lines": len(data.splitlines()), "answers": expected.decode().splitlines(),
                                 "samples": samples, "batch": {}}
        jobs = [(key, mode) for key in programs for mode in ("preloaded", *windows)]
        for i in range(-2, args.rounds):
            rng.shuffle(jobs)
            for key, mode in jobs:
                command, probe, batch = programs[key]
                if mode == "preloaded":
                    n = batch if case == "puzzle" else 1000
                    result["cases"][case]["batch"][key] = n
                    check = run([probe, str(n)], input=data, capture_output=True, timeout=30, check=True)
                    if check.stdout != expected + b"\n" or not check.stderr.strip().isdigit():
                        raise ValueError((key, case, check))
                    us = int(check.stderr) / (n * 1000)
                else:
                    us = windows[mode](command, data, expected) * 1000
                if i >= 0:
                    samples[key][mode].append(round(us, 6))
        for key, fields in samples.items():
            print(case, key, *(round(median(v), 3) for v in fields.values()), flush=True)
    args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")

if __name__ == "__main__":
    main()
