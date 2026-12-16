"""Regenerate full-sized Day 10 forests without distributing puzzle text."""
import hashlib
from random import Random


def tree(side, rng):
    """Wilson spanning tree. Erase loops by keeping only the last exit at a vertex."""
    n = side * side
    wall = 2 * side - 1
    tiles = [['#'] * wall for _ in range(wall)]
    visited = {n - 1}
    for start in range(n - 1):
        walk = {}
        p = start
        while p not in visited:
            r, c = divmod(p, side)
            choices = [y * side + x for x, y in ((c - 1, r), (c + 1, r), (c, r - 1), (c, r + 1))
                       if 0 <= x < side and 0 <= y < side]
            walk[p] = rng.choice(choices)
            p = walk[p]
        p = start
        while p not in visited:
            visited.add(p)
            y, x = divmod(p, side)
            p = walk[p]
            v, u = divmod(p, side)
            tiles[2*y][2*x] = tiles[y+v][x+u] = tiles[2*v][2*u] = '.'
    tiles[0][0], tiles[-1][-1] = '@', 'S'
    return [''.join(row) for row in tiles]


def region(side, count, seed):
    rng = Random(seed)
    rooms = [tree(side, rng) for _ in range(count)]
    edge = '#' * (2 * side * count + 1)
    rows = ['#' + '#'.join(row) + '#' for row in zip(*rooms, strict=True)]
    return '\n'.join([edge, *rows, edge]).encode('ascii')


def generated(raw, seed, only_second=False):
    groups = raw.rstrip(b'\n').split(b'\n\n')
    for i, group in enumerate(groups, 1):
        if only_second and i != 2:
            continue
        rows = group.splitlines()
        side = len(rows) // 2
        count = group.count(b'@')
        if len(rows) != 2*side+1 or len(rows[0]) != 2*side*count+1:
            raise ValueError('expected square rooms with shared walls')
        groups[i - 1] = region(side, count, seed if i == 2 else 100*seed + i)
    result = b'\n\n'.join(groups) + b'\n'
    if (len(result), result.count(b'#')) != (len(raw), raw.count(b'#')):
        raise ValueError('layout shape or density changed')
    return result


def withheld(revision):
    """Eight new seeds determined by the frozen compiler revision."""
    for i in range(8):
        data = f'mech-whole-maze-v1/{revision}/{i}'.encode('ascii')
        yield int.from_bytes(hashlib.sha256(data).digest()[:8], 'big')
