"""Reconstruct the independent Day 10 follow-up using its three spanning-tree distributions."""
from hashlib import sha256
from random import Random

from reserved import AUDITED
from whole_gen import tree


def edges(side, rng, method):
    n = side * side
    if method == 'kruskal':
        pool = [(a, a + d) for a in range(n) for d in (1, side)
                if a + d < n and (d == side or (a + 1) % side != 0)]
        rng.shuffle(pool)
        colors = list(range(n))
        for a, b in pool:
            x, y = colors[a], colors[b]
            if x != y:
                yield a, b
                colors = [x if z == y else z for z in colors]
    elif method == 'dfs':
        path, unseen = [0], set(range(1, n))
        while path:
            a = path[-1]
            x = a % side
            choices = [v for v in (a-1, a+1, a-side, a+side) if v in unseen and abs(v % side - x) <= 1]
            if choices:
                b = rng.choice(choices)
                path.append(b)
                unseen.remove(b)
                yield a, b
            else:
                path.pop()
    else:
        raise ValueError(method)


def layout(side, rng, method):
    if method == 'wilson':
        return tree(side, rng)
    width = 2*side-1
    cells = [['.' if x % 2 == y % 2 == 0 else '#' for x in range(width)] for y in range(width)]
    for a, b in edges(side, rng, method):
        cells[a//side + b//side][a%side + b%side] = '.'
    cells[0][0], cells[-1][-1] = '@', 'S'
    return [''.join(row) for row in cells]


def extensions(source):
    shapes = [(len(region.splitlines()) // 2, region.count(b'@'))
              for region in source.rstrip(b'\n').split(b'\n\n')]
    yield from layouts(shapes, f'advent-review-v2/{AUDITED}')


def layouts(shapes, prefix):
    """Regenerate an audit panel from its grid sizes, robot counts and seed rule."""
    for method in ('wilson', 'kruskal', 'dfs'):
        for i in range(8):
            label = f'{prefix}/{method}/{i}'
            seed = int.from_bytes(sha256(label.encode()).digest()[:8], 'big')
            regions = []
            for j, (side, count) in enumerate(shapes, 1):
                rng = Random(seed if j == 2 else seed*100+j)
                rooms = [layout(side, rng, method) for _ in range(count)]
                wall = '#' * (2*side*len(rooms)+1)
                rows = ['#'+'#'.join(line)+'#' for line in zip(*rooms, strict=True)]
                regions.append('\n'.join([wall, *rows, wall]))
            yield f'{method}-{seed}', ('\n\n'.join(regions)+'\n').encode()
