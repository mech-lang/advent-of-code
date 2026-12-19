"""Independent Day 1 input and expected-output generator. No private input."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from math import prod
from pathlib import Path
from random import Random
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SEED = 946702357
SIZES = (3, 127, 128, 129, 1023, 1024, 1025, 2047, 2048, 2049, 4095, 4096,
         4097, 8191, 8192, 8193, 16383, 16384, 16385, 65536, 200000, 1000000)


def digest(data):
    return sha256(data).hexdigest()


def inputs():
    rng = Random(SEED)
    for n in SIZES:
        for bound in (9, 8193, 999983):
            ids = [1, 2, 3] + [rng.randrange(bound) for _ in range(n - 3)]
            counts = Counter(ids)
            order = sorted(counts, key=lambda i: (-counts[i], i))
            expected = f"{prod(order[:3])}\n{prod(order[-3:])}\n".encode()
            lines = list(map(str, ids))
            if bound == 8193:
                lines[::257] = ["0" + s for s in lines[::257]]
                lines[1:1] = ["", "?", "18446744073709551616", "-3", "123x", "é"]
            data = ("\r\n" if bound == 8193 else "\n").join(lines).encode()
            yield n, bound, len(counts), data, expected


def checked(folder, study):
    path = folder / "01-short/solver"
    actual = digest(path.read_bytes())
    meta = json.loads((study / "builds.json").read_bytes())["cases"]["01-short"]
    if actual != meta["exe"]:
        raise ValueError("different release")
    return path, actual


def run(files):
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow("seed count spread unique bytes input expected output image timeout ns result".split())
    schedule = Random(8149326)
    for n, bound, unique, data, expected in inputs():
        if len(files) > 1 and (bound != 999983 or n not in (16385, 65536)):
            continue
        for _ in range(5 if len(files) > 1 else 1):
            schedule.shuffle(files)
            for exe, image in files:
                if digest(exe.read_bytes()) != image:
                    raise ValueError("executable changed")
                start = perf_counter_ns()
                try:
                    result = subprocess.run([exe], input=data, capture_output=True, timeout=30)
                    elapsed = perf_counter_ns() - start
                except subprocess.TimeoutExpired:
                    table.writerow([SEED, n, bound, unique, len(data), digest(data), digest(expected),
                                    "", image, 30, perf_counter_ns() - start, "timeout"])
                    raise
                ok = result.returncode == 0 and not result.stderr and result.stdout == expected
                table.writerow([SEED, n, bound, unique, len(data), digest(data), digest(expected),
                                digest(result.stdout), image, 30, elapsed, "completed" if ok else "failed"])
                if not ok or digest(exe.read_bytes()) != image:
                    raise ValueError("wrong output or identity drift")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("candidate", type=Path)
    p.add_argument("--scoped", type=Path)
    args = p.parse_args()
    files = [checked(args.candidate, HERE)]
    if args.scoped:
        files.append(checked(args.scoped, HERE.parent / "startup"))
    run(files)
