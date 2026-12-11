"""Check each Day 9 executable against examples and exhaustively enumerated small loops."""

from pathlib import Path
from random import Random
from subprocess import run
import argparse


PORTS = {'|': 'NS', '-': 'EW', 'F': 'SE', '7': 'SW', 'L': 'NE', 'J': 'NW', '.': 'NESW'}
COST = dict(zip('|-F7LJ', (2, 3, 5, 7, 11, 13)))
STEP = {'N': -1j, 'E': 1, 'S': 1j, 'W': -1}
GLYPH = {frozenset(STEP[d] for d in PORTS[c]): c for c in COST}


def price(shapes):
    return sum(COST[c] * (1 + int(p.imag) + 1000 * int(p.real)) for p, c in shapes.items())


def loops(width, height, walls):
    """Enumerate simple closed paths directly, without the Mech solver's deduction rules."""
    sites = {complex(x, y) for y in range(height) for x in range(width)} - walls
    start = min(sites, key=lambda p: (p.imag, p.real))

    def visit(path, left):
        if not left:
            if abs(path[-1] - start) == 1 and path[1].real > path[-1].real:
                yield {p: GLYPH[frozenset((path[i-1] - p, path[(i+1) % len(path)] - p))]
                       for i, p in enumerate(path)}
            return
        for step in STEP.values():
            q = path[-1] + step
            if q in left:
                yield from visit(path + [q], left - {q})

    return list(visit([start], sites - {start}))


def partial_price(given):
    """Recompute Part 1 by simultaneous updates of neighbor sets."""
    graph = {p: {p + STEP[d] for d in PORTS[c]} for p, c in given.items()}
    while True:
        updated = {}
        for p, choices in graph.items():
            mutual = {q for q in choices if p in graph.get(q, ())}
            forced = {q for q in mutual if len(graph[q]) == 2}
            updated[p] = forced if len(forced) == 2 else mutual
        if updated == graph:
            return price({p: GLYPH[frozenset(q-p for q in adj)]
                          for p, adj in graph.items() if len(adj) == 2})
        graph = updated


def generated():
    rng = Random(202609)
    for width, height, walls in [(2, 4, set()), (4, 3, set()), (4, 4, set()),
                                 (5, 4, {0, 1}), (4, 5, {1+2j, 2+2j})]:
        all_loops = loops(width, height, walls)
        assert all_loops
        for case in range(12):
            target = rng.choice(all_loops)
            given = {p: c if rng.random() < case / 11 else '.' for p, c in target.items()}
            board = ''.join(''.join(given.get(complex(x, y), '#') for x in range(width)) + '\n'
                            for y in range(height)).encode()
            # An ambiguous board can have several different, equally valid prices.
            answers = {price(loop) for loop in all_loops
                       if all(c == '.' or loop[p] == c for p, c in given.items())}
            yield board, partial_price(given), answers


def verify(executable, part_two=False):
    example = Path(__file__).with_name('example.txt').read_bytes()
    cases = [
        ('puzzle example', example, 290521, {662985}),
        ('last legal edge', b'F..7\nL..J\n', 60060, {78078}),
        ('backtrack after first guess', b'##F-7\nF....\n|.7..\nL...J\n', 113148, {319393}),
        ('already closed', b'F-7\n|#|\nL-J\n', 50104, {50104}),
        ('large example', b'..........\n.|.F..|...\n..|....-..\n...L.F-..J\nL...#...-.\n'
                          b'.....-...|\n..7#L..|..\n|.........\n..||..-.-.\n..........\n',
         1853455, {2663193}),
    ]
    cases.extend((f'generated {i}', *case) for i, case in enumerate(generated()))
    for name, board, first, seconds in cases:
        result = run([executable], input=board, capture_output=True, timeout=10)
        prefix = '' if part_two else f'{first}\n'
        outputs = {f'{prefix}{second}\n'.encode() for second in seconds}
        assert result.returncode == 0 and not result.stderr and result.stdout in outputs, (
            name, board, outputs, result)
    invalid = [b'F7#F7\nLJ#LJ\n', b'...\n...\n...\n', b'F7\nLL\n']
    for board in invalid:
        result = run([executable], input=board, capture_output=True, timeout=10)
        assert result.returncode and not result.stdout, (board, result)
    print(f'{executable.name} passed {len(cases) + len(invalid)} Day 9 cases')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--part-two', action='store_true', help='expect only the second answer')
    parser.add_argument('executables', type=Path, nargs='+')
    args = parser.parse_args()
    for executable in args.executables:
        verify(executable.resolve(), args.part_two)
