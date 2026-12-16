"""Independent black-box checks for the three two-window Mech programs.

Run against the binaries from either profile. No puzzle inputs are embedded.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from oracles import barcodes, forest  # noqa: E402


def boards(rng):
    for n in (1, 2, 3, 4, 9, 31, 63, 64, 65, 66, 127, 128, 129, 130):
        # For a bounding square of width k there are k rotations on the grid.
        aligned = sum((n-k)**2 for k in range(1, n))
        all_squares = sum(k*(n-k)**2 for k in range(1, n))
        yield f'dense-{n}', (('#'*n+'\n')*n).encode(), (aligned, all_squares)
    for i in range(48):
        width = (1, 2, 5, 13, 63, 64, 65, 128, 129, 173, 219, 257)[i % 12]
        height = rng.randint(1, 36)
        rows = [bytes(rng.choices(b'#....', k=rng.randint(1, width) if i % 2 else width))
                for _ in range(height)]
        sep = b'\r\n' if i % 3 else b'\n'
        raw = sep.join(rows) + (sep if i % 5 else b'')
        yield f'board-{i}', raw, forest(raw)
    for i, edge in enumerate((62, 63, 64, 65, 66, 127, 128, 129, 193)):
        # Isolate long, rotated squares at chunk boundaries.
        dy = 1 + i
        n = edge + dy + 1
        points = {(dy, 0), (n-1, dy), (edge, n-1), (0, edge)}
        raw = b'\n'.join(bytes(35 if (x, y) in points else 46 for x in range(n)) for y in range(n))
        yield f'long-edge-{edge}', raw, forest(raw)


def printer(rng):
    for i in range(100):
        n = (1, 2, 7, 8, 9, 15, 16, 17, 32, 63)[i % 10]
        alphabet = b'roygbv' + b'?'*(i % 19)
        rows = [bytes(rng.choices(alphabet, k=n)) for _ in range(1+i % 6)]
        sep = (b'\n', b'\r\n', b'\n\n', b'\r\n\r\n')[i % 4]
        raw = sep.join(rows)+(sep if i % 3 else b'')
        yield f'rows-{i}', raw, barcodes(raw)
    for i, raw in enumerate((b'?', b'r', b'r?r?o', b'?'*290, b'r??o???r', b'v\n\no', b'ro?gy??v'*30)):
        yield f'fixed-{i}', raw, barcodes(raw)
    for n in (2, 7, 8, 9, 16, 17, 33, 67, 131):
        seed = bytes(rng.choices(b'roygbv', k=n))
        raw = bytes(b if rng.getrandbits(1) else 63 for b in seed*6)
        yield f'periodic-{n}', raw, barcodes(raw)


def workshop(template, floor, name="T"):
    return f'Room "{name}":\n\n' + '\n'.join(template) + '\n\n' + '\n'.join(floor) + '\n'


def rooms():
    # The open horizontal corridor attains the lower bound set by the width.
    # Cycle, changing topology and offset cases use the same oracle.
    for i in range(30):
        n, size = 4 + i % 4, 5 + i % 6
        cx, cy = 1 + i % (n-2), 1 + (i//2) % (n-2)
        x, y = 1 + (i+1) % (size-2), 1 + (i//3) % (size-2)
        mode = ('cross', 'floor-cycle', 'graph-cycle', 'change', 'blocked')[i % 5]
        active = {(a, cy) for a in range(n)}
        if mode != 'change':
            active.update((cx, b) for b in range(n))
        if mode == 'graph-cycle':
            active.add((cx+1 if cx == 1 else cx-1, cy+1 if cy == 1 else cy-1))
        floors = {(a, y) for a in range(size)} | {(x, b) for b in range(size)}
        if mode == 'floor-cycle':
            floors.add((x+1 if x == 1 else x-1, y+1 if y == 1 else y-1))
        if mode == 'blocked':
            floors.remove((x, y))
        def draw(points, width, on, off):
            return [''.join(on if (a, b) in points else off for a in range(width)) for b in range(width)]
        t = workshop(draw(active, n, 'T', 'z'), draw(floors, size, '.', '#'))
        empty = {(0, y), (size-1, y), (x, 0), (x, size-1)}
        z = workshop(['z'*n]*n, draw(empty, size, '.', '#'), 'z')
        answer = 'unreachable' if mode == 'blocked' else size*n**9-1
        raw = (t+'\n'+z if i % 2 else z+'\n'+t).encode()
        yield f'{mode}-{i}', raw, (answer,)
    raw = workshop(['TTT']*3, ['#####', '.....', '#####', '#####', '#####'])
    yield 'off-center-multiple-entrances', raw.encode(), (5*3**9-1,)
    yield 'example', (HERE.parents[3]/'day-12/example.txt').read_bytes(), (19472200,)


def check(day, exe):
    rng = Random(70031479+day)
    suites = {3: boards(rng), 4: printer(rng), 12: rooms()}
    digest = sha256(exe.read_bytes()).hexdigest()
    count = 0
    for name, raw, answer in suites[day]:
        expected = ''.join(str(x)+'\n' for x in answer).encode()
        run = subprocess.run([exe], input=raw, capture_output=True, timeout=45)
        if (run.returncode, run.stdout, run.stderr) != (0, expected, b''):
            raise ValueError((day, name, expected, run.returncode, run.stdout[:100], run.stderr[:100]))
        print(json.dumps(dict(day=day, case=name, exe=digest, input=sha256(raw).hexdigest(),
                              expected=sha256(expected).hexdigest(), stdout=sha256(run.stdout).hexdigest())))
        count += 1
    if count != {3: 71, 4: 116, 12: 32}[day] or sha256(exe.read_bytes()).hexdigest() != digest:
        raise ValueError((day, count, 'incomplete suite or changed executable'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('day', type=int, choices=(3, 4, 12))
    p.add_argument('executable', type=Path)
    args = p.parse_args()
    check(args.day, args.executable.resolve())
