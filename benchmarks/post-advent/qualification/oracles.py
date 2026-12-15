"""Independent outputs for the two survey inputs per day. Accept local files only."""
from collections import Counter
from itertools import combinations
from math import prod
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent.parent


def inventory(raw):
    counts = Counter(int(n) for n in raw.split())
    order = sorted(counts, key=lambda n: (-counts[n], n))
    return prod(order[:3]), prod(order[-3:])


def robot(raw):
    colors = b'roygbv'
    moves = [colors.index(c) for c in b''.join(raw.split())]

    def distance(a, b):
        return (b - a) % 6 or 6

    total = sum(distance(a, b) for a, b in zip([0] + moves, moves))
    pending = Counter(moves)
    previous = best = 0
    while pending:
        previous, step = max(((b, distance(previous, b)) for b in pending), key=lambda p: p[1])
        best += step
        pending[previous] -= 1
        if not pending[previous]:
            del pending[previous]
    return total, best


def forest(raw):
    # Test diagonals. Each square contributes both diagonals.
    points = {(x, y) for y, line in enumerate(raw.splitlines()) for x, tree in enumerate(line) if tree == 35}
    regular = count = 0
    for (x, y), (u, v) in combinations(points, 2):
        a, b = x + u, y + v
        dx, dy = x - u, y - v
        if (a + dy) % 2 or (b - dx) % 2:
            continue
        if ((a + dy) // 2, (b - dx) // 2) in points and ((a - dy) // 2, (b + dx) // 2) in points:
            count += 1
            regular += abs(dx) == abs(dy)
    return regular // 2, count // 2


def barcodes(raw):
    def cost(row):
        known = [(i, c) for i, c in enumerate(row) if c != 63]
        for n in range(1, len(row) + 1):
            values = {}
            if all(values.setdefault(i % n, c) == c for i, c in known):
                return n
        raise ValueError('empty barcode')
    rows = raw.split()
    return sum(map(cost, rows)), cost(b''.join(rows))


def reference(day, path):
    raw = path.read_bytes()
    if day < 5:
        return (inventory, robot, forest, barcodes)[day-1](raw)
    lib = runpy.run_path(str(ROOT / f'day-{day:02d}' / 'reference.py'))
    if day == 5:
        return lib['microwave'](raw)[:2]
    if day == 7:
        points = lib['solve'](raw)
        if any(x.denominator != 1 for pt in points for x in pt):
            raise ValueError('nonintegral location')
        return tuple(tuple(int(x) for x in pt) for pt in points)
    if day == 12:
        return (lib['solve'](path)[0],)
    return lib['solve'](raw)
