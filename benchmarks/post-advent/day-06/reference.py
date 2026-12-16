"""Independently check both answers for a square wiring manual."""

from collections import defaultdict, deque
from itertools import product
from math import isqrt

ANCHORS = ((47, 30), (29, 59), (56, 35))


def distances(graph, starts):
    depth = dict.fromkeys(starts, 0)
    pending = deque(depth)
    while pending:
        here = pending.popleft()
        for there in graph[here] - depth.keys():
            depth[there] = depth[here] + 1
            pending.append(there)
    return depth


def solve(raw, anchors=ANCHORS, target=2026):
    links = defaultdict(set)
    for line in raw.splitlines():
        left, right = line.split(b"-")
        a = int(left)
        for label in right.split(b","):
            b = int(label)
            links[a].add(b)
            links[b].add(a)
    side = isqrt(len(links))
    assert side**2 == len(links) and side % 2 == 1
    assert sum(map(len, links.values())) == 4 * side * (side - 1)

    shore = distances(links, (v for v, neighbors in links.items() if len(neighbors) < 4))
    far = max(shore.values())
    center, = (v for v in shore if shore[v] == far)

    corner = min(v for v, adjacent in links.items() if len(adjacent) == 2)
    left = distances(links, [corner])
    right_corner = min(v for v in links if len(links[v]) == 2 and left[v] == side - 1)
    right = distances(links, [right_corner])
    space = {}
    for v in links:
        a, b = left[v], right[v]
        x, twice_remainder = divmod(a - b + side - 1, 2)
        assert twice_remainder == 0 and 0 <= x < side and 0 <= a - x < side
        space[v] = (x, a - x)
    assert len(set(space.values())) == len(links)

    def project(point, swap, direction):
        x, y = point[::-1] if swap else point
        return x * direction[0], y * direction[1]

    matches = []
    for swap in (False, True):
        for direction in product((-1, 1), repeat=2):
            start = project(space[1], swap, direction)
            origin = (anchors[0][0] - start[0], anchors[0][1] - start[1])

            def world(v):
                x, y = project(space[v], swap, direction)
                return x + origin[0], y + origin[1]

            if [world(v) for v in (1, 2, 3)] == list(anchors):
                matches.append(world(target))

    where, = matches
    return center, where
