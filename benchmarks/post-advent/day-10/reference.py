"""Verify both Day 10 answers for regions with one robot and shelter per component."""

from array import array
from collections import deque
from heapq import heappop, heappush
from itertools import combinations
from math import prod
from pathlib import Path
import argparse
import json


DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def neighbors(point):
    x, y = point
    return [(x + dx, y + dy) for dx, dy in DIRECTIONS]


def parse_region(rows):
    tiles = {(x, y): ch for y, line in enumerate(rows) for x, ch in enumerate(line) if ch != "#"}
    robots = [tile for tile, ch in tiles.items() if ch == "@"]
    shelters = {tile for tile, ch in tiles.items() if ch == "S"}
    assert len(robots) == len(shelters)
    seen = set()
    factors = []
    for start in robots:
        assert start not in seen
        cells = [start]
        ids = {start: 0}
        for point in cells:
            for candidate in neighbors(point):
                if candidate in tiles and candidate not in ids:
                    ids[candidate] = len(cells)
                    cells.append(candidate)
        goals = shelters.intersection(ids)
        assert len(goals) == 1
        goal = ids[goals.pop()]
        steps = [tuple(ids.get(q, i) for q in neighbors(p)) for i, p in enumerate(cells)]
        reverse = [[[] for _ in DIRECTIONS] for _ in cells]
        for source, destinations in enumerate(steps):
            for d, dest in enumerate(destinations):
                reverse[dest][d].append(source)
        seen.update(cells)
        factors.append((goal, steps, reverse))
    assert shelters <= seen
    return factors


def single_distances(goal, reverse):
    dist = [-1] * len(reverse)
    dist[goal] = 0
    queue = deque([goal])
    while queue:
        point = queue.popleft()
        for axis in reverse[point]:
            for previous in axis:
                if dist[previous] == -1:
                    dist[previous] = dist[point] + 1
                    queue.append(previous)
    return dist


def pair_distances(left, right):
    lg, _, la = left
    rg, _, ra = right
    stride = len(ra)
    distances = array("i", [-1]) * (len(la) * stride)
    distances[lg * stride + rg] = 0
    queue = deque([lg * stride + rg])
    while queue:
        state = queue.popleft()
        x, y = divmod(state, stride)
        next_distance = distances[state] + 1
        for direction in range(len(DIRECTIONS)):
            for a in la[x][direction]:
                base = a * stride
                for b in ra[y][direction]:
                    new = base + b
                    if distances[new] == -1:
                        distances[new] = next_distance
                        queue.append(new)
    return distances


def broadcast(factors):
    if not factors:
        return 0
    if len(factors) == 1:
        goal, _, reverse = factors[0]
        return single_distances(goal, reverse)[0]
    if len(factors) == 2:
        return pair_distances(*factors)[0]

    pairs = [(i, j, len(factors[j][1]), pair_distances(factors[i], factors[j]))
             for i, j in combinations(range(len(factors)), 2)]
    goal = tuple(factor[0] for factor in factors)
    transitions = [factor[1] for factor in factors]

    def heuristic(state):
        bound = 0
        for i, j, stride, distances in pairs:
            distance = distances[state[i] * stride + state[j]]
            if distance < 0:
                return -1
            bound = max(bound, distance)
        return bound

    start = (0,) * len(factors)
    first = heuristic(start)
    assert first >= 0
    pending = [(first, 0, start)]
    seen = {start: 0}
    while pending:
        _, neg_cost, state = heappop(pending)
        cost = -neg_cost
        if seen[state] != cost:
            continue
        if state == goal:
            return cost
        new_cost = cost + 1
        for direction in range(len(DIRECTIONS)):
            new = tuple(steps[at][direction] for steps, at in zip(transitions, state))
            known = seen.get(new)
            if known is not None and known <= new_cost:
                continue
            lower_bound = heuristic(new)
            if lower_bound >= 0:
                seen[new] = new_cost
                heappush(pending, (new_cost + lower_bound, -new_cost, new))
    raise ValueError("No broadcast moves reach all shelters")


def regions(raw):
    lines = raw.decode("ascii").splitlines()
    start = 0
    for end, row in enumerate([*lines, ""]):
        if not row.strip():
            if start < end:
                yield lines[start:end]
            start = end + 1


def details(raw):
    result = []
    for rows in regions(raw):
        factors = parse_region(rows)
        individual = sum(single_distances(goal, reverse)[0] for goal, _, reverse in factors)
        together = broadcast(factors)
        assert together >= 0
        result.append((individual, together))
    return result


def solve(raw):
    results = details(raw)
    return tuple(prod(column) for column in zip(*results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    results = details(args.input.read_bytes())
    if args.details:
        print(json.dumps(results))
    else:
        for column in zip(*results):
            print(prod(column))
