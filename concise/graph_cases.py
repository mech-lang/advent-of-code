"""Check product search against exhaustive BFS on reversible automata unrelated to mazes."""

import argparse
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from subprocess import run
from tempfile import TemporaryDirectory

from check import source

PROGRAM = """+> graph/search/product/*
+> text/*
+> @input := cli/stdin
+> @output := cli/stdout

rows := lines(@input/text)
numbers(text<string>) => <[u64]:1,_> := [v | v<u64> <- split(text)].
shape := numbers(rows[1])
goals := numbers(rows[2])
starts := numbers(rows[3])
targets := numbers(rows[4])
arc(p<u64>, d<u64>) => <u64> := targets[shape[2] * (p - 1) + d].
paths := reversible(shape[1], goals, shape[2], arc)
(found, cost) := a-star(paths, starts)
@output/line <- (found? | true => cost<string> | * => "none")
"""


def component(size, alphabet, rng, *, tree=False):
    """Pair each partial permutation with its inverse. Fix unused arcs."""
    edges = [[p] * alphabet for p in range(size)]
    inverse = alphabet // 2

    def connect(a, b, d):
        back = (d + inverse) % alphabet
        if a == b or edges[a][d] != a or edges[b][back] != b:
            return False
        edges[a][d], edges[b][back] = b, a
        return True

    for q in range(1, size):
        choices = list(product(range(q), range(alphabet)))
        rng.shuffle(choices)
        if not any(connect(p, q, d) for p, d in choices):
            raise ValueError("disconnected generator")
    if tree:
        return edges
    for _ in range(rng.randrange(size * alphabet)):
        connect(rng.randrange(size), rng.randrange(size), rng.randrange(alphabet))
    return edges


def distance(graphs, initial):
    pending = deque([(initial, 0)])
    seen = {initial}
    while pending:
        state, depth = pending.popleft()
        if not any(state):
            return str(depth)
        for d in range(len(graphs[0][0])):
            nxt = tuple(g[p][d] for g, p in zip(graphs, state, strict=True))
            if nxt not in seen:
                pending.append((nxt, depth + 1))
                seen.add(nxt)
    return "none"


def encode(graphs, starts):
    targets, roots, positions = [], [], []
    for g, start in zip(graphs, starts, strict=True):
        base = len(targets) + 1
        roots.append(base)
        positions.append(base + start)
        targets.extend([base + p for p in row] for row in g)
    lines = [[len(targets), len(targets[0])], roots, positions, sum(targets, [])]
    return ''.join(' '.join(map(str, line)) + '\n' for line in lines).encode()


def cases():
    rng = Random(2026121619)
    for i in range(80):
        alphabet = (2, 4, 4, 4, 6)[i % 5]
        graphs = [component(rng.randrange(1, 9), alphabet, rng) for _ in range(2 + i % 3)]
        positions = tuple(rng.randrange(len(g)) for g in graphs)
        expected = (distance(graphs, positions) + '\n').encode()
        yield encode(graphs, positions), expected
        yield encode(graphs[::-1], positions[::-1]), expected


def trees():
    """Exercise parent-order lookups, padding, ties, boundaries and fallback."""
    rng = Random(2026121701)
    for sizes in [(32, 6, 5), (33, 6, 5), (33, 33, 33), (34, 9, 7, 3),
                  (57, 8, 4), (65, 5, 7), (127, 5, 4), (209, 4, 3), (210, 4, 3)]:
        for trial in range(4):
            graphs = [component(n, 4, rng, tree=True) for n in sizes]
            starts = tuple(rng.randrange(1, n) for n in sizes)
            if trial == 3:
                starts = (*starts[:-1], 0)
            expected = (distance(graphs, starts) + '\n').encode()
            yield encode(graphs, starts), expected
            yield encode(graphs[::-1], starts[::-1]), expected
    # Chains use repeated labels. Compare the most similar and the
    # most different pairs, including a long required word.
    for labels in [(0, 0, 0), (0, 1, 2), (3, 1, 3)]:
        graphs = []
        for d, n in zip(labels, (68, 13, 8), strict=True):
            row = [[p] * 4 for p in range(n)]
            for p in range(1, n):
                row[p][d] = p - 1
                row[p-1][(d+2) % 4] = p
            graphs.append(row)
        starts = tuple(len(g)-1 for g in graphs)
        yield encode(graphs, starts), (distance(graphs, starts) + '\n').encode()


def check(mech, workspace, include_trees=False):
    module = workspace / 'src/stdlib/source/graph/search/product.mec'
    original = module.read_text()
    line = '    capacity := greater(128, base * weights_length * scale)'
    if original.count(line) != 1:
        raise ValueError('unknown capacity policy')
    print('library', sha256(original.encode()).hexdigest())
    data = list(cases())
    if len(data) != 160 or not any(answer == b'none\n' for _, answer in data):
        raise ValueError('missing cases')
    if include_trees:
        extra = list(trees())
        if len(extra) != 75:
            raise ValueError('missing tree cases')
        data.extend(extra)
    print('cases', len(data), 'unreachable', sum(answer == b'none\n' for _, answer in data))
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / 'tiny.mec').write_text(original.replace(line, '    capacity := 1u64'))
        for mode in ('default', 'tiny'):
            # A tiny test-only pool forces growth and retries on small graphs.
            # Neither test image is ever supplied to the timing harness.
            text = PROGRAM if mode == 'default' else PROGRAM.replace('graph/search/product', './tiny.mec')
            src, exe = root / (mode + '-test.mec'), root / mode
            src.write_text(text)
            run([mech, 'build', '--backend', 'cranelift', '--host', 'thin', '--offline',
                 '--workspace-root', workspace, '--config', source(10).with_name('run.mcfg'),
                 '--out', exe, src], capture_output=True, check=True)
            digest = sha256()
            for i, (raw, answer) in enumerate(data):
                r = run([exe], input=raw, capture_output=True, timeout=10)
                if (r.returncode, r.stdout, r.stderr) != (0, answer, b''):
                    raise ValueError((mode, i, raw, answer, r.stdout, r.stderr))
                digest.update(raw + r.stdout)
            print(mode, len(data), 'passed', digest.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mech', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--trees', action='store_true', help='include large tree products')
    args = parser.parse_args()
    check(args.mech.resolve(), args.workspace.resolve(), args.trees)
