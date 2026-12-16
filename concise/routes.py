"""Check the Day 12 route proof against explicit maps and forced recomputation."""
import argparse
from pathlib import Path
from random import Random
import re
import subprocess

from check import source, sha
from variants import compile_variant, walk


def maze(rng, n, gate, cycle):
    """Carve a spanning tree on odd cells. Optionally add a back edge."""
    nodes = [(x, y) for y in range(1, n, 2) for x in range(1, n, 2)]
    roots = {v: v for v in nodes}
    cells = set(nodes)
    edges = [(a, b) for a in nodes for b in nodes
             if a < b and abs(a[0] - b[0]) + abs(a[1] - b[1]) == 2]
    rng.shuffle(edges)
    for a, b in edges:
        if roots[a] == roots[b]:
            if not cycle:
                continue
            cycle = False
        else:
            roots = {v: roots[a] if k == roots[b] else k for v, k in roots.items()}
        cells.add(((a[0] + b[0]) // 2, (a[1] + b[1]) // 2))
    return cells | doors(n, gate)


def doors(n, gate):
    return {(gate, 0), (gate, n - 1), (0, gate), (n - 1, gate)}


def generate(rng, i, cyclic):
    names = list("Tq0" if i % 2 == 0 else "Tq09kLjsr")
    blank = "z"
    side = 5 if i % 3 else 7
    size = 7 if i % 4 else 5
    entrance = rng.choice(range(1, side, 2))
    opening = rng.choice(range(1, size, 2))
    tiles, floors = {}, {}
    order = names + [blank]
    rng.shuffle(order)
    parts = []
    for k in order:
        filled = set() if k == blank else maze(rng, side, entrance, cyclic and k == "T")
        ground = doors(size, opening) if k == blank else maze(rng, size, opening, i % 2)
        tiles[k] = ["".join(rng.choice(names) if (x, y) in filled else blank
                            for x in range(side)) for y in range(side)]
        floors[k] = ["".join("." if (x, y) in ground else "#"
                             for x in range(size)) for y in range(size)]
        parts.append(f'Room "{k}":\n\n' + '\n'.join(tiles[k]) + '\n\n' + '\n'.join(floors[k]))
    grid = ["T"]
    for expansion in (tiles, tiles, floors):
        grid = ["".join(row) for line in grid for row in zip(*(expansion[c] for c in line))]
    distance = walk(grid)
    if not isinstance(distance, int) or distance < 1:
        raise ValueError("fixture must have a nontrivial route")
    return ('\n\n'.join(parts) + '\n').encode(), f'{distance}\n'.encode()


def output(exe, case):
    run = subprocess.run([exe], input=case, capture_output=True, check=True, timeout=45)
    if run.stderr:
        raise ValueError(run.stderr)
    return run.stdout


def check(args):
    original = source(12).read_text()
    marker = 'apply(upper,[heads (upper_length + 1)],[d | (*,*,*,d) <- lower],level,goals[1])'
    enable = 'a < b],true)?'
    if original.count(marker) != 1 or original.count(enable) != 1:
        raise ValueError("review the probe sites for the new program")
    uniform = original.replace(enable, 'a < b],false)?')
    # Mutation control only. A successful proof becomes visible in stdout.
    probe = original.replace(marker, 'infinity')
    compiler = sha(args.mech.read_bytes())
    print("compiler", compiler)
    programs = [original, uniform, probe]
    reduced = [compile_variant(12, label, re.sub(r"level (==|<) 9", r"level \1 2", text), args)
               for label, text in zip(("normal", "weighted", "probe"), programs)]
    rng = Random(20261216)
    for cyclic in (False, True):
        count = 24
        for i in range(count):
            case, answer = generate(rng, i, cyclic)
            actual = [output(exe, case) for exe in reduced]
            expected = [answer, answer, answer if cyclic else b"unreachable\n"]
            if actual != expected:
                raise ValueError((i, cyclic, expected, actual))
        print("cycle" if cyclic else "tree", count, "maps passed, including path selection")
    if args.input:
        data = args.input.read_bytes()
        reference = args.answer.read_bytes()
        for label, text, expected in (("weighted-full", uniform, reference),
                                       ("probe-full", probe, b"unreachable\n")):
            exe = compile_variant(12, label, text, args)
            if output(exe, data) != expected:
                raise ValueError(label)
            print(label, "passed", sha(data), sha(exe.read_bytes()))
    if sha(args.mech.read_bytes()) != compiler or original != source(12).read_text():
        raise ValueError("compiler or source changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("mech", "workspace", "work", "input", "answer"):
        parser.add_argument("--" + field, type=lambda p: Path(p).resolve(),
                            required=field not in ("input", "answer"))
    args = parser.parse_args()
    if bool(args.input) != bool(args.answer):
        parser.error("provide both --input and --answer")
    args.work.mkdir(parents=True, exist_ok=False)
    check(args)
