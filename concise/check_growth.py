"""Compare the search with forced growth to exhaustive BFS on non-grid products."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from random import Random
from subprocess import run
from tempfile import TemporaryDirectory

from check import source
from graph_cases import PROGRAM, component, distance, encode


def examples():
    rng = Random(2026121640)
    # Cross rank, bitmap and LCS-word boundaries in both orders.
    for n in (33, 63, 64, 65, 127, 128, 129):
        for m in (n, 17):
            for _ in range(3):
                graphs = [component(v, 4, rng, tree=True) for v in (n, m)]
                yield graphs, (n-1, m-1)
                yield graphs[::-1], (m-1, n-1)
    # Long disjoint alphabets give many pending states and force several doublings.
    for n in (63, 64, 65, 127, 128, 129):
        graphs = []
        for d in (0, 1):
            arcs = [[i]*4 for i in range(n)]
            for i in range(1, n):
                arcs[i][d], arcs[i-1][d+2] = i-1, i
            graphs.append(arcs)
        yield graphs, (n-1, n-1)
    # A third cyclic component disables the table. Its ranks still use the original radix.
    for size in (33, 64, 65, 127, 128, 129):
        for _ in range(2):
            graphs = [component(v, 4, rng, tree=i < 2) for i,v in enumerate((size, 8, 6))]
            yield graphs, (size-1, 7, 5)


def main(mech, workspace):
    module = (workspace / 'src/stdlib/source/graph/search/product.mec').read_text()
    change = 'pair-search(w, guide, start, base * directions_length, lower)'
    if module.count(change) != 1:
        raise ValueError('could not force one-slot growth')
    data = [(encode(g,s), (distance(g,s)+'\n').encode()) for g,s in examples()]
    if len(data) != 102:
        raise ValueError('missing graph cases')
    print('library', sha256(module.encode()).hexdigest())
    with TemporaryDirectory() as path:
        root = Path(path)
        (root/'tiny.mec').write_text(module.replace(change, 'pair-search(w, guide, start, 1, lower)'))
        for mode in ('default', 'tiny'):
            program = PROGRAM if mode == 'default' else PROGRAM.replace('graph/search/product', './tiny.mec')
            src, exe = root / 'probe.mec', root / mode
            src.write_text(program)
            run([mech, 'build', '--backend', 'cranelift', '--host', 'thin', '--offline', '--workspace-root',
                 workspace, '--config', source(10).with_name('run.mcfg'), '--out', exe, src],
                check=True, capture_output=True)
            h = sha256()
            for i, (raw, expected) in enumerate(data):
                trial = run([exe], capture_output=True, input=raw, check=True, timeout=10)
                if trial.stdout != expected or trial.stderr:
                    raise ValueError((i, mode, trial.stdout, expected))
                h.update(raw + trial.stdout)
            print(mode, len(data), h.hexdigest())


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--mech', required=True, type=Path)
    parser.add_argument('--workspace', required=True, type=Path)
    args = parser.parse_args()
    main(args.mech.resolve(), args.workspace.resolve())
