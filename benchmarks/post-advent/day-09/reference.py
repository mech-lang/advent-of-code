"""Verify circuit-repair prices with tile domains and a single-loop search."""

from collections import deque

GLYPH_MASK = dict(zip("|-F7LJ", (5, 10, 6, 12, 3, 9)))
PRICE = dict(zip(GLYPH_MASK.values(), (2, 3, 5, 7, 11, 13)))
MASKS = tuple(PRICE)
PORT = tuple(sum(1 << mask for mask in MASKS if mask & (1 << direction)) for direction in range(4))
ALL = sum(1 << mask for mask in MASKS)
STEPS = ((-1, 0), (0, 1), (1, 0), (0, -1))


class Board:
    def __init__(self, raw):
        rows = raw.decode("ascii").splitlines()
        width = len(rows[0])
        assert width and all(len(row) == width for row in rows)
        assert all(tile in "|-F7LJ.#" for row in rows for tile in row)
        cells = [(y, x) for y, row in enumerate(rows) for x, tile in enumerate(row) if tile != "#"]
        self.positions = [1 + y + 1000*x for y, x in cells]
        indices = {point: index for index, point in enumerate(cells)}
        self.adjacent = []
        self.domains = []
        self.edges = []
        for i, (y, x) in enumerate(cells):
            tile = rows[y][x]
            choices = ALL if tile == "." else 1 << GLYPH_MASK[tile]
            links = []
            for direction, (dy, dx) in enumerate(STEPS):
                j = indices.get((y+dy, x+dx))
                if j is None:
                    choices &= ~PORT[direction]
                    continue
                reverse = PORT[(direction + 2) % 4]
                links.append((j, PORT[direction], reverse))
                if i < j:
                    self.edges.append((i, j, PORT[direction]))
            self.adjacent.append(links)
            self.domains.append(choices)
        assert all(self.domains)

    def propagate(self, domains, changed):
        pending = deque(changed)
        while pending:
            i = pending.popleft()
            first = domains[i]
            if not first:
                return False
            for j, port, reverse in self.adjacent[i]:
                current = domains[j]
                allowed = current
                if not first & port:
                    allowed &= ~reverse
                if not first & ~port:
                    allowed &= reverse
                if not allowed:
                    return False
                if allowed != current:
                    domains[j] = allowed
                    pending.append(j)
        return True

    def forbid_subcycles(self, domains):
        size = len(domains)
        parent = list(range(size))
        weights = [1] * size

        def component(i):
            while i != parent[i]:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        optional = []
        for i, j, port in self.edges:
            choices = domains[i]
            if not choices & port:
                continue
            if choices & ~port:
                optional.append((i, j, port))
                continue
            a, b = component(i), component(j)
            if a == b:
                if weights[a] != size:
                    return None
            else:
                if weights[a] < weights[b]:
                    a, b = b, a
                parent[b] = a
                weights[a] += weights[b]
        revised = set()
        for i, j, port in optional:
            a, b = component(i), component(j)
            if a == b and weights[a] < size:
                domains[i] &= ~port
                revised.add(i)
        return revised

    def prices(self, domains):
        return sum(n * PRICE[bits.bit_length()-1] for n, bits in zip(self.positions, domains)
                   if bits.bit_count() == 1)

    def complete(self, domains):
        while True:
            touched = self.forbid_subcycles(domains)
            if touched is None or not self.propagate(domains, touched):
                return
            if not touched:
                break

        unresolved = [(d.bit_count(), i) for i, d in enumerate(domains) if d.bit_count() > 1]
        if not unresolved:
            yield self.prices(domains)
            return
        _, i = min(unresolved)
        for mask in MASKS:
            choice = 1 << mask
            if domains[i] & choice:
                branch = domains.copy()
                branch[i] = choice
                if self.propagate(branch, [i]):
                    yield from self.complete(branch)


def solve(raw, unique=False):
    board = Board(raw)
    assert board.propagate(board.domains, range(len(board.domains)))
    first = board.prices(board.domains)
    answers = board.complete(board.domains.copy())
    second = next(answers)
    if unique:
        assert next(answers, None) is None, "The fixture has multiple completed circuits"
    return first, second
