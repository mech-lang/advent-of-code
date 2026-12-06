"""Build and compare both Day 4 Mech and Rust sources on the same raw stdin."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import platform
from random import Random
from statistics import median
from subprocess import run
from tempfile import mkdtemp
import sys

DAY = Path(__file__).resolve().parent
ADVENT = DAY.parent
sys.path.insert(0, str(ADVENT / "day-01"))
from benchmark import stdin_to_answer, timed_run

SEED = 20261204
SIZES = (10, 100, 1_000, 10_000, 100_000, 1_000_000)


def synthetic(size):
    rng = Random(SEED + size)
    motif = rng.choices(b"roygbv", k=max(2, int(size ** 0.5)))
    barcode = bytes(motif[i % len(motif)] if rng.randrange(3) == 0 else 63 for i in range(size))
    rows = []
    position = 0
    while position < len(barcode):
        width = rng.randint(4, 8)
        rows.append(barcode[position:position + width])
        position += width
    return b"\n".join(rows) + b"\n"


def reference(barcode):
    known = [(position, color) for position, color in enumerate(barcode) if color != 63]
    for period in range(1, len(barcode) + 1):
        seen = {}
        for position, color in known:
            if seen.setdefault(position % period, color) != color:
                break
        else:
            return period
    return 0


def oracle(payload, part):
    rows = payload.splitlines()
    return sum(map(reference, rows)) if part == 1 else reference(b"".join(rows))


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def build(command, name, part, report):
    result = run(command, cwd=ADVENT, capture_output=True, text=True, check=False)
    report["builds"][part][name] = {
        "command": command,
        "returncode": result.returncode,
        "stderr": result.stderr,
    }
    if result.returncode:
        print(f"Part {part} {name} build failed", file=sys.stderr)
        print(result.stderr.rstrip(), file=sys.stderr)
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mech", "workspace-root", "puzzle", "samples"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--size", type=int, action="append")
    parser.add_argument("--rounds", type=int, default=60)
    args = parser.parse_args()
    sizes = args.size or SIZES
    if args.rounds < 1 or min(sizes) < 1:
        parser.error("sizes and rounds must be positive")

    sources = {part: DAY / f"part{part}.mec" for part in (1, 2)}
    config = DAY / "run.mcfg"
    rust_source = DAY / "raw.rs"
    compiler = args.mech.resolve()
    tracked = [*sources.values(), config, rust_source, compiler,
               Path(__file__).resolve(), ADVENT / "day-01" / "benchmark.py"]
    digests = {str(path): digest(path) for path in tracked}

    args.samples = args.samples.resolve()
    args.samples.parent.mkdir(parents=True, exist_ok=True)
    build_dir = Path(mkdtemp(prefix="day4-build-", dir=args.samples.parent))
    report = {
        "platform": platform.platform(),
        "seed": SEED,
        "rounds": args.rounds,
        "warmups": 5,
        "commands": {},
        "builds": {part: {} for part in sources},
        "sha256": digests,
        "inputs": {},
        "windows": {},
    }
    commands = report["commands"]
    for part, source in sources.items():
        mech = build_dir / f"mech-part{part}"
        rust = build_dir / f"rust-part{part}"
        mech_build = [str(compiler), "build", "--backend", "cranelift", "--host", "thin",
                      "--offline", "--profile", "release", "--workspace-root",
                      str(args.workspace_root.resolve()), "--config", str(config),
                      "--out", str(mech), str(source)]
        if not build(mech_build, "Mech thin AOT", part, report):
            continue
        rust_build = [args.rustc, "--edition", "2024", "-O", "-C", "target-cpu=native"]
        if part == 2:
            rust_build.extend(["--cfg", "day4_part2"])
        rust_build.extend(["-o", str(rust), str(rust_source)])
        if build(rust_build, "Rust", part, report):
            commands[part] = {"Rust": [str(rust)], "Mech": [str(mech)]}
            for binary in (mech, rust):
                digests[str(binary)] = digest(binary)

    for path in tracked:
        if digest(path) != digests[str(path)]:
            raise RuntimeError(f"{path} changed during the build")

    fixtures = {str(size): synthetic(size) for size in sizes}
    fixtures["puzzle"] = args.puzzle.read_bytes()
    report["inputs"] = {
        label: {"bytes": len(payload), "sha256": sha256(payload).hexdigest(),
                "barcode_bytes": sum(map(len, payload.splitlines())), "answers": {}}
        for label, payload in fixtures.items()
    }
    args.samples.write_text(json.dumps(report, indent=2) + "\n")
    if not commands:
        return 1

    cases = {(label, part): (payload, str(oracle(payload, part)).encode())
             for label, payload in fixtures.items() for part in commands}
    for (label, part), (payload, expected) in cases.items():
        report["inputs"][label]["answers"][part] = int(expected)
        for command in commands[part].values():
            result = run(command, input=payload, capture_output=True, check=True, timeout=30)
            if result.stdout != expected + b"\n" or result.stderr:
                raise RuntimeError(f"{command} gave an incorrect result for {label}, part {part}: {result}")
    rng = Random(SEED)
    for window, measure in (("launch_to_exit", timed_run), ("stdin_to_answer", stdin_to_answer)):
        samples = {key: {name: [] for name in commands[key[1]]} for key in cases}
        for trial in range(-report["warmups"], args.rounds):
            order = list(cases)
            rng.shuffle(order)
            for key in order:
                arms = list(commands[key[1]])
                rng.shuffle(arms)
                for name in arms:
                    elapsed = measure(commands[key[1]][name], *cases[key])
                    if trial >= 0:
                        samples[key][name].append(elapsed)
        print(f"\n{window}")
        print("| Characters | Part | Rust (ms) | Mech thin (ms) | Mech × Rust | Paired × |")
        print("| --- | ---: | ---: | ---: | ---: | ---: |")
        summary = {}
        for (label, part), values in samples.items():
            rust, mech = median(values["Rust"]), median(values["Mech"])
            paired = median(a / b for a, b in zip(values["Mech"], values["Rust"], strict=True))
            key = f"{label}:p{part}"
            summary[key] = {"rust_ms": rust, "mech_ms": mech, "ratio": mech / rust,
                            "paired_ratio": paired, "samples_ms": values}
            print(f"| {label} | {part} | {rust:.3f} | {mech:.3f} | {mech/rust:.3f}× | {paired:.3f}× |")
        report["windows"][window] = summary
        args.samples.write_text(json.dumps(report, indent=2) + "\n")
        sys.stdout.flush()
    return 0 if len(commands) == len(sources) else 1


if __name__ == "__main__":
    sys.exit(main())
