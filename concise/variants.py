"""Change only Mech source, then check each variant against independent answers."""
import argparse
from collections import deque
from pathlib import Path
from random import Random
import re
import subprocess as sp
import sys

from check import QUAL, ROOT, sha, source


def compile_variant(day, label, text, args):
    original = source(day)
    if original.read_text() == text:
        raise ValueError("variant did not change")
    src = args.work / (label + ".mec")
    exe = args.work / label
    src.write_text(text)
    sp.run([args.mech, "build", "--backend", "cranelift", "--host", "thin", "--offline",
            "--workspace-root", args.workspace, "--config", original.with_name("run.mcfg"),
            "--out", exe, src], cwd=ROOT, check=True, stdout=sp.DEVNULL)
    return exe


def packing(args):
    original = source(3).read_text()
    for bits in (1, 17, 31):
        text = original.replace("start <- 1..64..=", f"start <- 1..{bits}..=")
        text = text.replace("n >= 64)? | true => not(0u64)",
                            f"n >= {bits})? | true => shift-left-wrap(1, {bits}) - 1")
        exe = compile_variant(3, f"packing-{bits}", text, args)
        run = sp.run([sys.executable, QUAL / "source-review/check.py", "3", exe],
                     check=True, stdout=sp.PIPE)
        print(exe.name, sha(text.encode()), len(run.stdout.splitlines()), "passed")


def walk(board):
    """Ordinary breadth-first search on the entire unfolded board."""
    frontier = deque((0, y, 0) for y, row in enumerate(board) if row[0] == ".")
    seen = set()
    while frontier:
        x, y, cost = frontier.popleft()
        if (x, y) in seen:
            continue
        seen.add((x, y))
        if x == len(board) - 1:
            return cost
        for a, b in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if 0 <= a < len(board) and 0 <= b < len(board) and board[b][a] == ".":
                frontier.append((a, b, cost + 1))
    return "unreachable"


def workshops(args, names, seed, count, label):
    rng = Random(seed)
    original = source(12).read_text()

    def square(n, cell):
        return ["".join(cell() for _ in range(n)) for _ in range(n)]

    for depth in (1, 2, 3):
        text = re.sub(r"level (==|<) 9", lambda m: f"level {m[1]} {depth}", original)
        exe = compile_variant(12, f"{label}-{depth}", text, args)
        reached = 0
        for i in range(count):
            tiles = {k: square(2 + i % 2, lambda: rng.choice(names)) for k in names}
            probability = 0.42 + 0.11 * (i % 6)
            floors = {k: square(3 + i % 3, lambda: "." if rng.random() < probability else "#")
                      for k in names}
            sections = [f'Room "{k}":\n\n' + "\n".join(tiles[k]) + "\n\n" + "\n".join(floors[k])
                        for k in names]
            board = ["T"]
            for grids in [tiles] * depth + [floors]:
                board = ["".join(row) for line in board for row in zip(*(grids[c] for c in line))]
            expected = walk(board)
            reached += expected != "unreachable"
            run = sp.run([exe], input=("\n\n".join(sections) + "\n").encode(), timeout=15,
                         capture_output=True, check=True)
            if run.stderr or run.stdout != f"{expected}\n".encode():
                raise ValueError((depth, i, expected, run.stdout))
        print(exe.name, sha(text.encode()), f"{count} passed,", reached, "reachable")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("mech", "workspace", "work"):
        parser.add_argument("--" + option, type=lambda p: Path(p).resolve(), required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=False)
    compiler = sha(args.mech.read_bytes())
    print("compiler", compiler)
    packing(args)
    workshops(args, "TzV", 813714, 100, "depth")
    workshops(args, "TzVqB05HjKmn", 813715, 40, "parallel-depth")
    if sha(args.mech.read_bytes()) != compiler:
        raise ValueError("compiler changed")
