"""Compare Day 6 standalone programs on identical wiring manuals."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
from runpy import run_path
from statistics import median

DAY = Path(__file__).resolve().parent
SIDES = (3, 5, 11, 23, 31, 51, 101, 301)


def grid(side, seed, *, sparse=False, duplicate=False, line_ending="\n"):
    random = Random(seed)
    count = side * side
    if sparse:
        ids = set()
        while len(ids) < count:
            ids.add(random.getrandbits(64))
        ids = sorted(ids)
    else:
        ids = list(range(count))
    random.shuffle(ids)
    wires = {}
    for position in range(count):
        steps = []
        if position % side + 1 < side:
            steps.append(1)
        if position + side < count:
            steps.append(side)
        for step in steps:
            left, right = ids[position], ids[position + step]
            if random.getrandbits(1):
                left, right = right, left
            wires.setdefault(left, []).append(right)
            if duplicate and random.random() < 0.5:
                wires.setdefault(right, []).extend([left, left])
    rows = list(wires.items())
    random.shuffle(rows)
    lines = (f"{light}-" + ",".join(map(str, adjacent)) for light, adjacent in rows)
    text = line_ending.join(lines).encode()
    if line_ending == "\n":
        text += b"\n"
    return text, ids[count // 2]


def fixtures():
    cases = {
        "sample": ((DAY / "example.txt").read_bytes(), 6, 3),
        "one": (b"18446744073709551615-\n", 18446744073709551615, 1),
    }
    for side in SIDES:
        data, answer = grid(side, 20261206 + side)
        cases[f"grid-{side}"] = (data, answer, side)
    for side in (3, 7, 11):
        data, answer = grid(side, 20261216 + side, sparse=True,
                            duplicate=True, line_ending="\r\n")
        cases[f"sparse-{side}"] = (data, answer, side)
    return cases


def main():
    cases = fixtures()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--c", required=True, type=Path)
    parser.add_argument("--mech", required=True, type=Path)
    parser.add_argument("--before", type=Path, help="Optional earlier Mech binary")
    parser.add_argument("--case", action="append", choices=cases)
    parser.add_argument("--rounds", type=int, default=101)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    programs = {"C": args.c.resolve(), "thin AOT": args.mech.resolve()}
    if args.before:
        programs["earlier thin AOT"] = args.before.resolve()
    timing = run_path(str(DAY.parent / "day-01" / "benchmark.py"))
    windows = {"launch-to-exit": timing["timed_run"],
               "stdin-to-answer": timing["stdin_to_answer"]}
    warmups = 5
    order = Random(20261206)
    report = {
        "platform": platform.platform(),
        "rounds": args.rounds,
        "warmups": warmups,
        "binary_sha256": {name: sha256(path.read_bytes()).hexdigest()
                          for name, path in programs.items()},
        "cases": {},
    }
    for name, (data, answer, _) in cases.items():
        for path in programs.values():
            windows["launch-to-exit"]([path], data, str(answer).encode())
        print(f"Verified {name} = {answer}", flush=True)
    selected = args.case or ["sample", "grid-11", "grid-31", "grid-51", "grid-101",
                             "grid-301", "sparse-11"]
    for name in selected:
        data, answer, side = cases[name]
        measurements = {}
        for window, measure in windows.items():
            samples = {label: [] for label in programs}
            trial_order = []
            for trial in range(-warmups, args.rounds):
                entries = list(programs)
                order.shuffle(entries)
                for label in entries:
                    elapsed = measure([programs[label]], data, str(answer).encode())
                    if trial >= 0:
                        samples[label].append(elapsed)
                if trial >= 0:
                    trial_order.append(entries)
            medians = {label: median(times) for label, times in samples.items()}
            ratios = {label: value / medians["C"] for label, value in medians.items()
                      if label != "C"}
            measurements[window] = {"median_ms": medians, "relative_to_c": ratios,
                                    "samples_ms": samples, "order": trial_order}
            print(name, window, medians, ratios, flush=True)
        report["cases"][name] = {"side": side, "bytes": len(data), "answer": answer,
                                 "input_sha256": sha256(data).hexdigest(), **measurements}
    args.out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
