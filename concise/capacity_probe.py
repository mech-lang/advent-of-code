"""Count expansions in test-only copies. No probe executable contributes timings."""
from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from balanced_study import FIXTURES, ROOT_DIR, pt, read
from check import source

MODULE = 'mech:std/graph/search/product'
STEP = '4294967296u64'


def rewrite(library, tiny=False):
    def patch(old, new):
        nonlocal library
        if library.count(old) != 1:
            raise ValueError('unknown library site ' + old)
        library = library.replace(old, new)

    # Count first visits that actually generate successors. Add 2^32 at
    # each growth, which disambiguates growth even if the next round is short.
    patch('    (out, added) := (fresh ∧ s != 0)?',
          '    work := (fresh ∧ s != 0)? | true => total + 1 | * => total.\n'
          '    (out, added) := (fresh ∧ s != 0)?')
    if '  resume-pair(' in library:
        patch('count<u64>, cap<u64>) => answer<(words, u64, u64, u64)>',
              'count<u64>, cap<u64>, total<u64>) => answer<(words, u64, u64, u64)>')
        patch('count<u64>, cap<u64>) => distance<u64>', 'count<u64>, cap<u64>, total<u64>) => distance<u64>')
        patch('priority, 0u64, g + 1)', 'priority, 0u64, work + 1)')
        patch('priority, pending, 0u64)', 'priority, pending, work)')
        patch('priority, pending, cap).', 'priority, pending, cap, work).')
        patch('mem, header, f, count, cap)', 'mem, header, f, count, cap, total)')
        patch('priority, pending, 2 * cap + 4).', f'priority, pending, 2 * cap + 4, work-next).')
        patch('    distance := (pending == 0)?', f'    work-next := result + {STEP}\n    distance := (pending == 0)?')
        patch('header, lower - 1, 1, cap).', 'header, lower - 1, 1, cap, 0).')
        if tiny:
            patch('base * directions_length, lower)', '1, lower)')
    else:
        # The previous implementation discards work on exhaustion. Carry
        # the cumulative count across restarts separately from the search.
        patch('f<u64>, count<u64>) => answer<u64>', 'f<u64>, count<u64>, total<u64>) => answer<u64>')
        patch('cap<u64>, lower<u64>) => distance<u64> :=\n    (moves, weights, base) := w',
              'cap<u64>, lower<u64>, total<u64>) => distance<u64> :=\n    (moves, weights, base) := w')
        patch('=> g + 2\n      | (*, true, *) => 1', '=> 2 * work + 2\n      | (*, true, *) => 2 * work + 1')
        patch('cap, priority, pending).', 'cap, priority, pending, work).')
        patch('mem, cap, lower - 1, 1)', 'mem, cap, lower - 1, 1, total)')
        patch('''distance := (found == 1, found > 1)?
      | (true, *) => pair-search(w, g, start, cap * 2, lower)
      | (*, true) => found - 1''', f'''distance := (found % 2 == 1, found > 1)?
      | (true, *) => pair-search(w, g, start, cap * 2, lower, found / 2 + {STEP})
      | (*, true) => found / 2''')
        patch('start, base * 4, lower)', 'start, base * 4, lower, 0)')
    return library


def check(src, inputs, workspace, mech):
    data = read(inputs, 'inputs.json')
    pt.require(pt.seal(data) == FIXTURES, 'wrong fixtures')
    cases = {k: ((inputs/study/k/'input').read_bytes(), hashes['input'])
             for study in ('mazes','extra') for k,hashes in data[study].items()}
    cases.update({k: ((inputs/'daily'/k/'input/10').read_bytes(), v['10-short']['input'])
                  for k,v in data['daily'].items() if k != 'original'})
    pt.require(len(cases) == 77, 'incomplete inventory')
    states = {}
    for label, (raw, digest) in cases.items():
        pt.require(pt.digest(raw) == digest, 'different input')
        part, = [part for part in raw.rstrip(b'\n').split(b'\n\n') if part.count(b'@') == 2]
        states[label] = part + b'\n'
    print('case,prior_restarts,prior_expansions,current_growths,current_expansions,tiny_growths,tiny_expansions')
    results = {k: [] for k in states}
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        file = path/'test.mec'
        file.write_text(source(10).read_text().replace('graph/search/product/*', './probe.mec/*'))
        for mode, module in [('prior', src), ('current', workspace/'src/stdlib/source/graph/search/product.mec'),
                             ('tiny', workspace/'src/stdlib/source/graph/search/product.mec')]:
            plan = read(ROOT_DIR.parent/'field/original' if mode == 'prior' else ROOT_DIR, 'plan.json')
            build = plan['cases']['10-short']['build']
            pt.require(pt.file_digest(module) == build['dependencies'][MODULE]['sha256'], 'wrong module')
            pt.require(pt.file_digest(source(10)) == build['source'], 'wrong source')
            (path/'probe.mec').write_text(rewrite(module.read_text(), mode == 'tiny'))
            binary = path/mode
            run([mech, 'build', '--backend', 'cranelift', '--host', 'thin', '--offline', '--workspace-root',
                 workspace, '--config', source(10).with_name('run.mcfg'), '--out', binary, file],
                check=True, capture_output=True)
            counts = {}
            for label, region in states.items():
                if region not in counts:
                    proc = run([binary], input=region, check=True, capture_output=True, timeout=10)
                    pt.require(not proc.stderr and len(proc.stdout.splitlines()) == 2, 'probe failed')
                    counts[region] = divmod(int(proc.stdout.splitlines()[1]), 1 << 32)
                results[label].extend(counts[region])
    for label, (r, old, g, now, small, tiny) in sorted(results.items()):
        pt.require(now == tiny > 0 and small >= g and old >= now, 'different traversal ' + label)
        pt.require((r == 0) == (old == now) and small > 0, 'unexpected restart count')
        print(label, r, old, g, now, small, tiny, sep=',')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for flag in ('prior','inputs','workspace','mech'):
        parser.add_argument('--'+flag, type=Path, required=True)
    args = parser.parse_args()
    check(args.prior, args.inputs, args.workspace, args.mech)
