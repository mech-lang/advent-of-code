"""Check a Day 7 executable on different equation shapes and input orders."""

import argparse
from pathlib import Path
from random import Random
from runpy import run_path
from subprocess import run


def station(i):
    name = ""
    while i >= 0:
        name = chr(ord("A") + i % 26) + name
        i = i // 26 - 1
    return "STATION" + name


def generated(rng):
    # Exercise both sides of the sparse cutoff and bitset word boundaries.
    for n in (2, 3, 7, 15, 29, 30, 31, 32, 33, 62, 63, 64, 65, 96, 127, 128, 129, 256, 512):
        names = [station(i) for i in range(n)]
        names[-1], names[n // 2 - 1] = "SHOVEL", "X"
        for shape in ("chain", "star", "mix"):
            coordinates = [(7000, 8000)]
            lines = [f"{names[0]} is at 7000,8000"]
            for i, name in enumerate(names[1:], 1):
                if shape == "mix" and i % 4 == 2:
                    a, b = i - 1, rng.randrange(i - 1)
                    if any((x + y) % 2 for x, y in zip(coordinates[a], coordinates[b])):
                        b = a
                    x, y = ((p + q) // 2 for p, q in zip(coordinates[a], coordinates[b]))
                    lines.append(f"{name} is between {names[a]} and {names[b]}")
                else:
                    parent = i - 1 if shape == "chain" else (0 if shape == "star" else rng.randrange(i))
                    dx, dy = 2 * rng.randint(-6, 6), 2 * rng.randint(-6, 6)
                    px, py = coordinates[parent]
                    x, y = px + dx, py + dy
                    lines.append(f"{name} is {dx:+},{dy:+} from {names[parent]}")
                coordinates.append((x, y))
            rng.shuffle(lines)
            yield f"{shape}-{n}", ("\n".join(lines) + "\n").encode(), (coordinates[-1], coordinates[n // 2 - 1])


def cases(puzzle):
    root = Path(__file__).resolve().parent
    audit = (root / "example.txt").read_bytes().rstrip() + b"\nX is +1,-1 from SHOVEL\n"
    fixtures = {"example": (audit, ((10185, 13797), (10186, 13796)))}
    if puzzle:
        manual = puzzle.read_bytes()
        reference = root.parent / "benchmarks/post-advent/day-07/reference.py"
        fixtures["puzzle"] = (manual, run_path(str(reference))["solve"](manual))
    rng = Random(20261207)
    for name, (manual, expected) in fixtures.items():
        lines = manual.splitlines()
        for i in range(10):
            if i:
                rng.shuffle(lines)
            end = b"\n" if i % 2 == 0 else b"\r\n"
            yield f"{name}-{i}", end.join(lines) + (end if i % 3 else b""), expected
    yield from generated(rng)
    # The two targets depend on one another. Neither can be assigned
    # from a single remaining unknown. Exercise the full pivoted solve
    # with a matrix large enough to trigger sparse storage.
    fixed = [f"{station(i)} is at {i},{i}" for i in range(40)]
    cyclic = [
        "A is at 10,20", "B is at 40,80",
        "X is between SHOVEL and B", "SHOVEL is between X and A",
    ]
    yield "cyclic", ("\n".join(cyclic + fixed) + "\n").encode(), ((20, 40), (30, 60))
    yield "singular sparse", ("\n".join(cyclic + fixed + fixed[:1]) + "\n").encode(), None
    yield "inconsistent targets", ("\n".join(
        fixed + ["SHOVEL is at 1,2", "X is +1,+1 from ABSENT"]
    ) + "\n").encode(), None
    yield "references only", (
        b"A is between X and SHOVEL\nA is +10,+20 from SHOVEL\nA is at 30,40\n"
    ), ((20, 20), (40, 60))
    yield "no SHOVEL", b"X is at 1,2\n", None
    yield "neither target", b"A is at 1,2\n", None
    yield "no X", b"SHOVEL is at 1,2\n", None
    yield "malformed", b"X is at 1,2\nSHOVEL is at bad,3\n", None
    yield "undetermined", b"X is at 1,2\nSHOVEL is +5,+2 from ABC\n", None
    yield "singular", b"X is at 1,2\nSHOVEL is at 4,5\nX is at 1,2\n", None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--puzzle", type=Path, help="also check a private input with the post-Advent reference solver")
    args = parser.parse_args()
    for count, (name, payload, expected) in enumerate(cases(args.puzzle), 1):
        result = run([args.executable.resolve()], input=payload, capture_output=True, timeout=15)
        if expected is None:
            assert result.returncode and not result.stdout, (name, result)
        else:
            output = "".join(f"{x},{y}\n" for x, y in expected).encode()
            assert not result.returncode and not result.stderr and result.stdout == output, (name, result, output)
    print(f"{args.executable.name} passed {count} Day 7 cases")
