"""Test an ordinary frequency query for observed, absent and repeated keys."""
from collections import Counter
import argparse
import csv
from pathlib import Path
from random import Random
import subprocess
import sys

from stress import digest, HERE


def run(folder, study):
    rng = Random(340152)
    with (study / "check-queries.csv").open() as checks:
        records = list(csv.DictReader(checks))
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow("case kind program image input expected output".split())
    for program in ("probe-keys", "probe-repeat"):
        exe = folder / program
        image = digest(exe.read_bytes())
        if {row["exe"] for row in records if row["program"] == program} != {image}:
            raise ValueError("unexpected executable")
        for i in range(100):
            a, b, c, d = 0, rng.getrandbits(62) + 1, (1 << 63) + rng.getrandbits(61), (1 << 64) - 1
            probes = [("ordered", [a, b, c, d]), ("missing", [1, b - 1, c + 1, d - 1]),
                      ("duplicate", [a, b, b, d]), ("tail-inversion", [a, b, d, c]),
                      ("reverse", [d, c, b, a])]
            samples = rng.choices([a, b, c, d, b + 1, c - 1, rng.getrandbits(64)],
                                  k=(1, 3, 15, 256, 4097)[i // len(probes) % 5])
            counts = Counter(samples)
            kind, keys = probes[i % len(probes)]
            if program == "probe-repeat":
                keys = keys + probes[(i + 2) % len(probes)][1]
            raw = ("\n".join(map(str, keys + samples)) + "\n").encode()
            selected = keys if len(keys) == 4 else [keys[j] for j in (0, 3, 4, 7)]
            expected = "".join(f"{counts[v]}\n" for v in selected).encode()
            result = subprocess.run([exe], input=raw, capture_output=True, timeout=8, check=True)
            if result.stderr or result.stdout != expected:
                raise ValueError((program, i, kind, expected, result.stdout))
            table.writerow([i, kind, program, image, digest(raw), digest(expected), digest(result.stdout)])
        if digest(exe.read_bytes()) != image:
            raise ValueError("executable changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("probes", type=Path)
    p.add_argument("--scoped", action="store_true")
    args = p.parse_args()
    run(args.probes.resolve(), HERE.parent / "startup" if args.scoped else HERE)
