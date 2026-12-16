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


def component(size, alphabet, rng):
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


def check(mech, workspace):
    module = workspace / 'src/stdlib/source/graph/search/product.mec'
    original = module.read_text()
    line = '    capacity := greater(128, base * weights_length * scale)'
    if original.count(line) != 1:
        raise ValueError('unknown capacity policy')
    print('library', sha256(original.encode()).hexdigest())
    data = list(cases())
    if len(data) != 160 or not any(answer == b'none\n' for _, answer in data):
        raise ValueError('missing cases')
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
    args = parser.parse_args()
    check(args.mech.resolve(), args.workspace.resolve())
