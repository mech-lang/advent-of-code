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


def selected_pairs(order, old_anchors, squared):
    if not squared:
        return {(i,j) for i,x in enumerate(order) for j,y in enumerate(order)
                if i < j and (x in old_anchors or y in old_anchors)}
    # Recompute from the actual distances on each test graph. The index
    # is zero-based here, while the bit positions in the probe are one-based.
    distances = {2:[0,1,2], 5:[0,1,1,1,1], 9:[0], 12:[0,1,1,2], 13:[0,1,1,2]}
    rows = [distances[i] for i in order]
    stride = max(map(len, rows))
    scores = [stride * sum(d*d for d in row) // len(row) for row in rows]
    peak = max(scores)
    return {(i,j) for i,x in enumerate(scores) for j,y in enumerate(scores) if i < j
            and (peak in (x,y) or 5 * (x + y) * len(scores) >= 9 * sum(scores))}


def test(mech, workspace, squared=False):
    library = workspace / 'src/stdlib/source/graph/search/product.mec'
    text = library.read_text()
    budget = 'pair-count <= 16 ∨ '
    if budget in text:
        if not squared:
            raise ValueError('use --squared for the current graph library')
        # Also exercise the ranking rule with a zero table budget.
        run_probe(mech, workspace, text.replace(budget, ''), sha(text.encode()), squared, False)
    run_probe(mech, workspace, text, sha(text.encode()), squared, budget in text)


def run_probe(mech, workspace, text, library_hash, squared, all_pairs):
    # Observe the pairs in a temporary copy. No timed binary imports this copy.
    start = text.index('    widths := [', text.index('  guide-search('))
    end = text.index('(5.2) ', start)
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
                pairs = selected_pairs(order, anchors, squared)
                if all_pairs:
                    pairs = {(i,j) for i in range(len(order)) for j in range(i+1, len(order))}
                expected = sum(1 << (4*i+j) for i,j in pairs)
                raw = (' '.join(map(str, order))+'\n').encode()
                p = subprocess.run([binary], input=raw, capture_output=True, timeout=5)
                if (p.returncode, p.stdout, p.stderr) != (0, f'{expected}\n'.encode(), b''):
                    raise ValueError((order, expected, p.stdout, p.stderr))
                count += 1
        print('library', library_hash)
        print('test-only source', sha(probe.encode()))
        print(count, 'ordered factor selections passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mech', type=Path, required=True)
    parser.add_argument('--workspace', type=Path, required=True)
    parser.add_argument('--squared', action='store_true', help='test the shared-frontier selection policy')
    args = parser.parse_args()
    test(args.mech.resolve(), args.workspace.resolve(), args.squared)
