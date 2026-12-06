"""Compare the standard Day 4 sources with the matching LuaJIT program."""
import argparse
from hashlib import file_digest, sha256
from importlib import util
import json
from pathlib import Path
from random import Random
from shutil import which
from statistics import median
from subprocess import run, TimeoutExpired
import platform

day = Path(__file__).resolve().parent
advent = day.parent
spec = util.spec_from_file_location("day4_benchmark", day / "benchmark.py")
fixtures = util.module_from_spec(spec)
spec.loader.exec_module(fixtures)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mech", type=Path, required=True)
parser.add_argument("--jit", type=Path, required=True)
parser.add_argument("--puzzle", type=Path, required=True)
parser.add_argument("--samples", type=Path, required=True)
parser.add_argument("--size", action="append", type=int)
parser.add_argument("--rounds", type=int, default=32)
parser.add_argument("--large-rounds", type=int, default=6)
parser.add_argument("--luajit", type=Path)
args = parser.parse_args()
if args.rounds < 1 or args.large_rounds < 1 or (args.size and min(args.size) < 1):
    parser.error("sizes and rounds must be positive")
args.mech = args.mech.resolve()
args.jit = args.jit.resolve()
lua_path = args.luajit or which("luajit")
if not lua_path:
    parser.error("supply LuaJIT with --luajit or add it to PATH")
lua = Path(lua_path).resolve()
script = day / "raw.lua"
inputs = {str(n): fixtures.synthetic(n) for n in args.size or (10, 100, 1000, 10000)}
inputs["puzzle"] = args.puzzle.read_bytes()
config = day / "run.mcfg"
baselines = {"Interpreter": "LuaJIT -joff", "JIT": "LuaJIT -jon"}
commands = {}
for part in (1, 2):
    source = day / f"part{part}.mec"
    commands[part] = {
        "Interpreter": [args.mech, "run", "--quiet", "--deny-default-capabilities",
                        "--no-default-capabilities", "--allow-read", day, "--config", config, source],
        "JIT": [args.jit, source, config],
        "LuaJIT -joff": [lua, "-joff", script, str(part)],
        "LuaJIT -jon": [lua, "-jon", script, str(part)],
    }
    commands[part] = {mode: list(map(str, cmd)) for mode, cmd in commands[part].items()}
def sha_of(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()

files = [args.mech, args.jit, Path(__file__), config, script, lua,
         day / "part1.mec", day / "part2.mec", day / "benchmark.py", advent / "day-01/benchmark.py"]
report = {
    "commands": commands,
    "platform": platform.platform(),
    "sha256": {str(path): sha_of(path) for path in files},
    "inputs": {label: {"sha256": sha256(payload).hexdigest(), "bytes": len(payload)}
               for label, payload in inputs.items()},
    "references": baselines,
    "windows": {},
}
rng = Random(40261204)
for window, timer in (("launch_to_exit", fixtures.timed_run), ("stdin_to_answer", fixtures.stdin_to_answer)):
    rows = report["windows"][window] = {}
    for part, routes in commands.items():
        for label, payload in inputs.items():
            expected = str(fixtures.oracle(payload, part)).encode()
            repeats = args.rounds if label != "puzzle" and int(label) <= 1000 else args.large_rounds
            broken, samples = {}, {mode: [] for mode in routes}
            order = list(routes)
            for index in range(-3, repeats):
                rng.shuffle(order)
                for mode in order:
                    if mode in broken:
                        continue
                    try:
                        sample = timer(routes[mode], payload, expected)
                    except (RuntimeError, TimeoutExpired) as e:
                        broken[mode] = "external 30-second watchdog" if isinstance(e, TimeoutExpired) else str(e)
                        continue
                    if index >= 0:
                        samples[mode].append(sample)
            times = {mode: median(values) for mode, values in samples.items() if len(values) == repeats}
            ratios = {mode: times[mode] / times[ref] for mode, ref in baselines.items()
                      if mode in times and ref in times}
            row = {"trials": repeats, "answer": int(expected), "sample_ms": samples,
                   "milliseconds": times, "ratios": ratios, "unavailable": broken}
            rows[f"{part}:{label}"] = row
            print(window, part, label, times, ratios, broken, flush=True)
            args.samples.write_text(json.dumps(report, indent=2) + "\n")
