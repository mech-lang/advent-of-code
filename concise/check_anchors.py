"""Test the pair selection itself, without depending on a wall-clock threshold."""
import argparse
from itertools import permutations
from pathlib import Path
import subprocess
import tempfile

from check import source, sha

# Four disjoint reversible graphs. The track, star and offset track have
# total root distances 3, 4 and 4 but means 1, 4/5 and 1 respectively.
PROGRAM = """+> ./probe.mec/*
+> text/split
+> @input := cli/stdin
+> @output := cli/stdout

targets<[u64]> := [2 1 1 1 3 2 1 2 3 3 2 3 5 6 7 8 5 5 4 5 6 6 6 4 4 7 7 7 8 4 8 8 9 9 9 9 11 10 10 10 12 11 10 11 13 12 11 12 13 13 12 13]
arc(p<u64>, d<u64>) => <u64> := targets[4 * (p - 1) + d].
starts := [n | n<u64> <- split(@input/text)]
track := reversible(13, [1 4 9 11], 4, arc)
(found, mask) := a-star(track, starts)
@output/line <- mask<string>
"""


def test(mech, workspace):
    library = workspace / 'src/stdlib/source/graph/search/product.mec'
    text = library.read_text()
    # Observe the pairs in a temporary copy. No timed binary imports this copy.
    start = text.index('    widths := [', text.index('  guide-search('))
    end = text.index('(5.2) Projecting', start)
    probe = text[:start] + '''    score := 1 + sum([bits/shift-left-wrap(1u64, 4 * (a - 1) + b - 1)
      | (a, b) <- pairs]).

''' + text[end:]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        entry, binary = folder / 'pairs.mec', folder / 'solver'
        entry.write_text(PROGRAM)
        (folder / 'probe.mec').write_text(probe)
        subprocess.run([mech, 'build', '--backend', 'cranelift', '--host', 'thin', '--offline',
                        '--workspace-root', workspace, '--config', source(10).with_name('run.mcfg'),
                        '--out', binary, entry], check=True, stdout=subprocess.DEVNULL)
        count = 0
        for starts, anchors in [((2, 5, 9), {2}), ((2, 5, 9, 12), {2, 12}),
                                ((2, 5, 9, 13), {13})]:
            for order in permutations(starts):
                expected = sum(1 << (4*i+j) for i, x in enumerate(order) for j, y in enumerate(order)
                               if i < j and (x in anchors or y in anchors))
                raw = (' '.join(map(str, order))+'\n').encode()
                p = subprocess.run([binary], input=raw, capture_output=True, timeout=5)
                if (p.returncode, p.stdout, p.stderr) != (0, f'{expected}\n'.encode(), b''):
                    raise ValueError((order, expected, p.stdout, p.stderr))
                count += 1
        print('library', sha(text.encode()))
        print('test-only source', sha(probe.encode()))
        print(count, 'ordered factor selections passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mech', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    args = parser.parse_args()
    test(args.mech.resolve(), args.workspace.resolve())
