"""Regenerate the two audit panels, then optionally check an executable or the reference."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
import subprocess

from balanced_extensions import layouts
from balanced_study import AFTER, FIXTURES, ROOT_DIR, pt, read
from field_study import ORACLE, QUAL
from reserved import AUDITED

RESULTS = '6516095025635a46988c24b2b448f8a59f6fb4ed'
HOLDOUT = '0c0e50ec4ebfd8e2cc19511a99fc8136073102d5559984cbba77cf1e3a97f21e'
# (lattice side, connected components) for the five regions in each test.
SHAPES = ((4, 4), (3, 12), (4, 5), (8, 3), (24, 2))
AUDIT = Path(__file__).resolve().parent/'replication'


def audit_fixtures():
    frozen = read(ROOT_DIR, 'inputs.json')
    pt.require(pt.seal(frozen) == FIXTURES, 'changed baseline')
    seen = {row['input'] for group in ('extra', 'mazes') for row in frozen[group].values()}
    seen.update(cases[AFTER]['input'] for cases in frozen['daily'].values())
    pt.require(len(seen) == 77, 'baseline layout count')
    new = {}
    for visit in read(AUDIT, 'holdout-plans.json').values():
        case = visit['cases'][AFTER]
        pair = {field: case[field] for field in ('input', 'stdout')}
        pt.require(new.setdefault(visit['layout'], pair) == pair, 'different fixture on revisit')
    pt.require(pt.seal(new) == HOLDOUT, 'changed holdout inputs or answers')
    pt.require(len(seen | {row['input'] for row in new.values()}) == 101, 'repeated layout')
    return frozen['extra'], new


def cases(fixtures=None):
    panels = (f'advent-review-v2/{AUDITED}', f'advent-review-v3/{RESULTS}')
    for prefix, expected in zip(panels, audit_fixtures(), strict=True):
        data = dict(layouts(SHAPES, prefix))
        pt.require(data.keys() == expected.keys(), 'different seed set')
        for key, raw in data.items():
            pt.require(pt.digest(raw) == expected[key]['input'], 'different layout ' + key)
            yield key, raw, expected[key]['stdout']

    if fixtures is not None:
        # pair0-first8 already includes the original Day 10 input.
        frozen = read(ROOT_DIR, 'inputs.json')
        for key, expected in frozen['mazes'].items():
            raw = (fixtures/'mazes'/key/'input').read_bytes()
            pt.require(pt.digest(raw) == expected['input'], 'different layout ' + key)
            yield key, raw, expected['stdout']
        for key, day in frozen['daily'].items():
            if key == 'original':
                continue
            raw = (fixtures/'daily'/key/'input/10').read_bytes()
            pt.require(pt.digest(raw) == day[AFTER]['input'], 'different layout ' + key)
            yield key, raw, day[AFTER]['stdout']


def check(solver=None, reference=False, fixtures=None):
    if reference:
        path = QUAL.parent/'day-10/reference.py'
        pt.require(pt.file_digest(path) == ORACLE, 'changed reference')
        solve = runpy.run_path(str(path))['solve']
    if solver:
        print('Testing executable', pt.file_digest(solver), flush=True)
    tested = set()
    for name, raw, answer in cases(fixtures):
        if reference:
            pt.require(pt.digest(pt.render(10, list(solve(raw)))) == answer, 'reference mismatch ' + name)
        if solver:
            run = subprocess.run([solver], input=raw, capture_output=True, timeout=30)
            pt.require(run.returncode == 0 and not run.stderr and pt.digest(run.stdout) == answer,
                       'solver mismatch ' + name)
        tested.add(pt.digest(raw))
    pt.require(len(tested) == (101 if fixtures is not None else 48), 'incomplete regression set')
    checks = ['inputs']
    if reference:
        checks.append('reference outputs')
    if solver:
        checks.append('solver outputs')
    print(len(tested), 'distinct layouts matched', ', '.join(checks))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--solver', type=Path, help='trusted Day 10 executable to check')
    parser.add_argument('--reference', action='store_true', help='recompute both answers in Python')
    parser.add_argument('--fixtures', type=Path, help='also check layouts in a private balanced_inputs.py directory')
    args = parser.parse_args()
    check(args.solver.resolve() if args.solver else None, args.reference, args.fixtures)
