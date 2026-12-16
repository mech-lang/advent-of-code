"""Recreate the paired room layouts and generate new trees without storing puzzle text."""
from math import prod
from random import Random
import runpy

from check import QUAL
from timing import pt


def maze(rng):
    """Randomized Kruskal on a 3 by 3 lattice. Carve each accepted edge."""
    nodes = [10 * y + 2 * x for y in range(3) for x in range(3)]
    edges = [(a, b) for a in nodes for b in nodes if b-a in (2, 10)]
    rng.shuffle(edges)
    group = {i: i for i in nodes}
    cells = ['#'] * 25
    for i in nodes:
        cells[i] = '.'
    for a, b in edges:
        if group[a] != group[b]:
            cells[(a + b) // 2] = '.'
            group = {i: group[a] if v == group[b] else v for i, v in group.items()}
    cells[0], cells[-1] = '@', 'S'
    return [''.join(cells[i:i+5]) for i in range(0, 25, 5)]


def layouts(challenge=False):
    identity = list(range(1, 13))
    orders = {}
    rng = Random(1612202663)
    for i in range(9):
        row = rng.sample(identity, 12) if i else identity
        for order in (row, [17-j if j in (8, 9) else j for j in row]):
            first = next(j for j in order if j in (8, 9))
            orders[f'pair{i}-first{first}'] = order
    for seed in range(2026121602, 2026121606):
        orders[f'trees-{seed}'] = seed
    if challenge:
        # Set aside until the shared-frontier implementation was frozen.
        for seed in range(2026121612, 2026121616):
            orders[f'trees-{seed}'] = seed
    items = list(orders.items())
    Random(2026121610).shuffle(items)
    return dict(items)


def fixtures(raw, challenge=False):
    """Only region two changes. Recompute every new region with all-pairs A*."""
    ref = runpy.run_path(str(QUAL.parent / 'day-10/reference.py'))
    groups = raw.decode('ascii').rstrip('\n').split('\n\n')
    rows = groups[1].splitlines()
    pt.require(len(rows) == 7 and all(len(r) == 73 and set(r[::6]) == {'#'} for r in rows),
               'expected separating walls')
    rooms = [[r[6*i+1:6*i+6] for r in rows[1:-1]] for i in range(12)]
    original = ref['details'](raw)
    seen = set()
    for label, layout in layouts(challenge).items():
        if isinstance(layout, int):
            rng = Random(layout)
            cells = [maze(rng) for _ in rooms]
        else:
            pt.require(sorted(layout) == list(range(1, 13)), label)
            cells = [rooms[i-1] for i in layout]
        field = [rows[0], *('#' + '#'.join(line) + '#' for line in zip(*cells)), rows[-1]]
        groups[1] = '\n'.join(field)
        data = ('\n\n'.join(groups)+'\n').encode()
        pt.require(len(data) == len(raw) and data not in seen, label)
        seen.add(data)
        answers = original.copy()
        if isinstance(layout, int):
            answers[1] = ref['solve'](groups[1].encode())
        elif label == 'pair0-first8':
            pt.require(data == raw, 'input mismatch')
        yield label, data, pt.render(10, [prod(column) for column in zip(*answers)])
