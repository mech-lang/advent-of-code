"""Run the source and Lua references with randomized before/after ordering."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from random import Random
from shutil import which
from statistics import median
from subprocess import TimeoutExpired, run
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("advent", "previous", "current", "samples"):
        parser.add_argument("--" + flag, required=True, type=Path)
    parser.add_argument("--thin-one", type=Path)
    parser.add_argument("--thin-two", type=Path)
    parser.add_argument("--puzzle", type=Path)
    parser.add_argument("--rounds", type=int, default=21)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    day = args.advent / "day-02"
    sys.path.insert(0, str(args.advent / "day-01"))
    spec = spec_from_file_location("day2", day / "benchmark_part1.py")
    reference = module_from_spec(spec)
    spec.loader.exec_module(reference)
    lua = Path(which("luajit")).resolve()
    lua_source = Path(__file__).resolve().with_name("robot-reference.lua")
    config = day / "run.mcfg"
    sizes = [10, 100, 1000, 10000, 100000, 1000000]
    fixtures = {n: reference.fixture(n) for n in sizes}
    puzzle_length = None
    if args.puzzle:
        payload = args.puzzle.read_bytes()
        program = b"".join(payload.splitlines())
        current, distance = 0, 0
        for color in program:
            target = b"roygbv".index(color)
            distance += (target - current) % 6 or 6
            current = target
        puzzle_length = len(program)
        fixtures[puzzle_length] = (payload, str(distance).encode())
    rng = Random(20261202)
    digest = lambda path: sha256(path.read_bytes()).hexdigest()
    report = {
        "rounds": args.rounds, "warmups": 3,
        "configuration_sha256": digest(config),
        "lua_reference_sha256": digest(lua_source),
        "binaries_sha256": {
            name: digest(path) for name, path in [
                ("previous_mech", args.previous), ("mech", args.current), ("luajit", lua)
            ]
        },
        "parts": {},
    }

    for part, thin in [(1, args.thin_one), (2, args.thin_two)]:
        source = day / f"part{part}.mec"
        commands = {
            "interpreter": [args.current, "--interpret", source, config],
            "jit": [args.current, source, config],
            "throughput": [args.current, "--throughput", source, config],
            "previous_jit": [args.previous, source, config],
            "previous_throughput": [args.previous, "--throughput", source, config],
            "lua_joff": [lua, "-joff", lua_source, str(part)],
            "lua_jon": [lua, "-jon", lua_source, str(part)],
        }
        if part == 1:
            commands["previous_interpreter"] = [args.previous, "--interpret", source, config]
        if thin:
            commands["thin_aot"] = [thin]
        commands = {name: list(map(str, command)) for name, command in commands.items()}
        table = {"source_sha256": digest(source), "cases": []}
        report["parts"][part] = table
        if thin:
            table["thin_executable_sha256"] = digest(thin)
        if part == 2:
            table["previous_interpreter"] = "Hosted interpreter declined the source."

        for size, (payload, part_one) in sorted(fixtures.items()):
            if part == 1:
                expected = part_one
            else:
                # Use the explicit greedy algorithm as the independent check.
                buttons = Counter(b"".join(payload.splitlines()))
                wheel = b"roygbv"
                current, distance = 0, 0
                while buttons:
                    for steps in range(6, 0, -1):
                        stop = (current + steps) % 6
                        if buttons[wheel[stop]]:
                            current = stop
                            buttons[wheel[stop]] -= 1
                            if buttons[wheel[stop]] == 0:
                                del buttons[wheel[stop]]
                            distance += steps
                            break
                expected = str(distance).encode()
            case = {
                "length": size,
                "kind": "puzzle" if size == puzzle_length else "generated",
                "input_sha256": sha256(payload).hexdigest(),
                "answer_sha256": sha256(expected).hexdigest(),
            }
            table["cases"].append(case)
            available = {}
            for name, command in commands.items():
                try:
                    result = run(command, input=payload, capture_output=True, timeout=30)
                except TimeoutExpired:
                    if not name.startswith("previous_"):
                        raise
                    case.setdefault("unsupported", {})[name] = "Timed out after 30 seconds."
                    continue
                if result.returncode != 0 or result.stdout != expected + b"\n":
                    if not name.startswith("previous_"):
                        raise AssertionError((part, size, name, result.returncode, result.stderr))
                    diagnostic = result.stderr.decode().splitlines()
                    case.setdefault("unsupported", {})[name] = (
                        diagnostic[-1] if diagnostic else f"Incorrect result, exit {result.returncode}."
                    )
                    continue
                available[name] = command
            if args.smoke:
                print(part, size, sorted(available), flush=True)
                continue
            for window, measure in [
                ("launch_ns", reference.timed_run),
                ("stdin_ns", reference.stdin_to_answer),
            ]:
                samples = {name: [] for name in available}
                for trial in range(-report["warmups"], args.rounds):
                    order = list(available)
                    rng.shuffle(order)
                    for name in order:
                        duration = measure(available[name], payload, expected)
                        if trial >= 0:
                            samples[name].append(round(duration * 1_000_000))
                case[window] = {
                    "samples": samples,
                    "medians": {name: median(values) for name, values in samples.items()},
                }
            print(part, size, {w: case[w]["medians"] for w in ("launch_ns", "stdin_ns")}, flush=True)
    if not args.smoke:
        args.samples.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
