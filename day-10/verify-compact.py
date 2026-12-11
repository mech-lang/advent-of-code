"""Compare both Day 10 answers with exhaustive searches on small disjoint graphs."""

from collections import deque
from pathlib import Path
from random import Random
from subprocess import run
import sys


def exhaustive(board):
    cells = {x + y * 1j: c for y, row in enumerate(board) for x, c in enumerate(row) if c != '#'}
    robots = tuple(p for p, c in cells.items() if c == '@')
    goals = {p for p, c in cells.items() if c == 'S'}
    directions = (1, -1, 1j, -1j)
    distance = dict.fromkeys(goals, 0)
    queue = deque(goals)
    while queue:
        p = queue.popleft()
        for d in directions:
            q = p + d
            if q in cells and q not in distance:
                distance[q] = distance[p] + 1
                queue.append(q)

    seen = {robots}
    queue = deque([(robots, 0)])
    while queue:
        state, depth = queue.popleft()
        if set(state) == goals:
            return sum(distance[p] for p in robots), depth
        for d in directions:
            child = tuple(p + d if p + d in cells else p for p in state)
            if child not in seen:
                seen.add(child)
                queue.append((child, depth + 1))
    return None


def verify(binary):
    def check(data, expected):
        result = run([binary], input=data, capture_output=True, timeout=15)
        if expected is None:
            assert result.returncode and not result.stdout, (data, result)
        else:
            output = f"{expected[0]}\n{expected[1]}\n".encode()
            assert (result.returncode, result.stdout, result.stderr) == (0, output, b''), (data, result)

    example = Path(__file__).with_name('example.txt').read_bytes()
    check(example, (48384, 11424))
    check(b'\r\n\r\n' + example.replace(b'\n', b'\r\n') + b'\r\n', (48384, 11424))
    check(b'\n\r\n\n', (1, 1))
    for n in (1, 2, 17, 65, 256):
        check(('#'.join(['@S'] * n) + '\n').encode(), (n, 1))
    for invalid in (b'@@SS', b'@#S', b'@.S.S', b'@@S#S..', b'@S#S@'):
        check(invalid + b'\n', None)

    rng = Random(10)
    for case in range(70):
        height = 2 + case % 2
        rooms = []
        for _ in range(1 + case % 4):
            width = rng.randrange(2, 5)
            tiles = ['.'] * (width * height)
            a, b = rng.sample(range(len(tiles)), 2)
            tiles[a], tiles[b] = '@', 'S'
            rooms.append([''.join(tiles[i:i + width]) for i in range(0, len(tiles), width)])
        board = ['#'.join(row) for row in zip(*rooms)]
        check(('\n'.join(board) + '\n').encode(), exhaustive(board))
    # Straddle the exact-pair threshold and the 64-bit path-mask boundary.
    for length in (31, 32, 33, 63, 64, 65, 127, 128, 129):
        board = ['@' + '.' * (length - 2) + 'S#@..S']
        check((board[0] + '\n').encode(), exhaustive(board))
    print('Day 10 examples, invalid layouts, wide states and exhaustive checks passed')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 verify-compact.py PATH_TO_COMPILED_PROGRAM')
    verify(Path(sys.argv[1]).resolve())
