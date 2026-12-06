"""Compare two builds of the raw solver in adjacent, randomized pairs."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
from random import Random
from statistics import median

from benchmark import DAY, ROOT, interpreted_command, stdin_to_answer, timed_run, verify_fixtures, workload


def commands(paths, config):
    mech, jit, aot = (path.resolve() for path in paths)
    source = DAY / "raw.mec"
    return {
        "AOT": [aot, DAY / "launch.json", "-", "--"],
        "JIT": [jit, source, config],
        "interpreter": interpreted_command(mech, source, config),
    }


def argument_label(argument):
    if isinstance(argument, Path):
        return str(argument.relative_to(ROOT)) if argument.is_relative_to(ROOT) else str(argument)
    return argument


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("--previous", "--current"):
        parser.add_argument(option, type=Path, nargs=3, required=True, metavar=("MECH", "HOSTED_JIT", "AOT"))
    parser.add_argument("--revisions", nargs=2, metavar=("PREVIOUS", "CURRENT"))
    parser.add_argument("--case", action="append", nargs=2, type=int, metavar=("LINES", "DISTINCT"))
    parser.add_argument("--config", type=Path, default=DAY / "run.mcfg", help="one run policy shared by both builds")
    parser.add_argument("--rounds", type=int, default=64)
    parser.add_argument("--whole-process", action="store_true",
                        help="measure launch through exit instead of stdin to answer")
    parser.add_argument("--samples", type=Path, required=True)
    args = parser.parse_args()
    cases = [tuple(case) for case in args.case] if args.case else [(10, 4), (100, 4), (1000, 4), (1000, 120), (100000, 120)]
    if args.rounds < 4 or len(set(cases)) != len(cases) or any(n < k or k < 3 for n, k in cases):
        parser.error("use at least four rounds and unique cases with at least three distinct keys")

    config = args.config.resolve()
    builds = {"previous": commands(args.previous, config), "current": commands(args.current, config)}
    for runners in builds.values():
        verify_fixtures(runners)
    inputs = {case: workload(*case) for case in cases}
    measure = timed_run if args.whole_process else stdin_to_answer
    pairs = {(case, mode): [] for case in cases for mode in builds["current"]}
    for case, mode in pairs:
        for _ in range(3):
            for runners in builds.values():
                measure(runners[mode], *inputs[case])

    rng = Random(2026)
    order = list(pairs)
    for _ in range(args.rounds):
        rng.shuffle(order)
        for case, mode in order:
            versions = list(builds)
            rng.shuffle(versions)
            times = {v: measure(builds[v][mode], *inputs[case]) for v in versions}
            pairs[case, mode].append({"first": versions[0], **times})

    files = {"day-01/" + name: file_digest(DAY / name) for name in (
        "launch.json", "raw.mec", "benchmark.py", "compare_compilers.py",
    )}
    files[argument_label(config)] = file_digest(config)
    invocations = {}
    for version, runners in builds.items():
        invocations[version] = {}
        for mode, (exe, *arguments) in runners.items():
            label = version + "/" + mode
            files[label] = file_digest(exe)
            invocations[version][mode] = [label, *map(argument_label, arguments)]

    rows = []
    for case in cases:
        payload, answer = inputs[case]
        samples = {mode: pairs[case, mode] for mode in builds["current"]}
        rows.append(dict(entries=case[0], distinct=case[1], bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                         answer=answer.decode(), milliseconds=samples))
        for mode, trials in samples.items():
            previous = median(t["previous"] for t in trials)
            current = median(t["current"] for t in trials)
            change = median(t["current"] - t["previous"] for t in trials)
            print(f"{case[0]:>7,} lines {case[1]:>3} keys {mode:11}  {previous:.3f} -> {current:.3f} ms"
                  f"  paired change {change * 1000:+.1f} us")

    args.samples.write_text(json.dumps(dict(
        timer=measure.__name__, rounds=args.rounds, warmups=3, shuffle_seed=2026, platform=platform.platform(),
        revisions=args.revisions, commands=invocations, file_sha256=files, cases=rows,
    ), indent=2) + "\n")


if __name__ == "__main__":
    main()
