"""Freeze input families before timing. No solver or input bytes belong in the archive."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from math import prod
from pathlib import Path
from random import Random
import runpy
import shutil
from tempfile import TemporaryDirectory

from changed_inputs import make
from check import QUAL, ROOT
from evidence import verify_replay
from order_study import AFTER, PEER, WARMUPS, day_protocol, pt
from parity import retained, verify_oracles
from permutations import fixtures, layouts
from timing import TOOLS
from whole_gen import generated, withheld

HOME = ROOT / 'concise/field'
REVISION = '5425a1e623b12153bd51f38e2dcc961c63c92406'
ALL_DAYS = '7576a3ddf4b8ba638a8196b0497915e4fb8d87d84147f6abab08f5836fbec47e'
AUDIT = 'ee345ce63a8842a5804e9ec788443860e77d18d235f056a2fef02bda10440301'
ORACLE = '3fcc26a6bdc6e4b251e9cf835e0db7a99bd7e1529dc9c7a0e96e159c55bfa5d7'
BLOCKS, ROUNDS = 4, 32
CHANGED_ROUNDS = 192
# Canonical {case: {input, stdout}} digests exclude run IDs and measurements.
CHANGED_FIXTURES = '6b8326fe114b69d41fef9bd784597973b443bd4c85ecad874858fc8436547aa9'
MAZE_FIXTURES = '100d707390c870ad958916f17d058c7281a5e0954a9804f24fca675d29c0f320'
AUDIT_SEEDS = range(69121600, 69121608)


def read(folder, name):
    return json.loads((folder / name).read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def original(folder):
    plan = read(folder, 'plan.json')
    pt.require((folder/'pin').read_text().strip() == pt.seal(plan) == ALL_DAYS, 'unexpected study')
    pt.require(all(plan['tools'][k] == pt.file_digest(p) for k, p in TOOLS.items()), 'changed collector')
    pt.require(all(plan['cases'][k] == c for k, c in retained().items()), 'peer change')
    verify_oracles(plan)
    verify_replay(folder, plan)
    return plan


def maze_keys():
    return [*layouts(True),
            *(f'second-{seed}' for seed in AUDIT_SEEDS),
            *(f'every-{seed}' for seed in AUDIT_SEEDS),
            *(f'new-{seed}' for seed in withheld(REVISION))]


def maze_inputs(raw):
    oracle = QUAL.parent / 'day-10/reference.py'
    pt.require(pt.file_digest(oracle) == ORACLE, 'changed graph reference')
    solve = lru_cache(None)(runpy.run_path(str(oracle))['solve'])
    yield from fixtures(raw, True)
    for key in maze_keys()[len(layouts(True)):]:
        category, seed = key.split('-')
        data = generated(raw, int(seed), only_second=category == 'second')
        regions = data.rstrip(b'\n').split(b'\n\n')
        pt.require(len(regions) == 5, 'missing region')
        answers = [prod(column) for column in zip(*map(solve, regions), strict=True)]
        yield key, data, pt.render(10, answers)


def schedule(plan, inputs):
    keys = maze_keys()
    pt.require(list(inputs) == keys and len(keys) == 50, 'layout inventory')
    pt.require(len({v['input'] for v in inputs.values()}) == len(keys), 'duplicate layout')
    pt.require(pt.seal({k: inputs[k] for k in keys if not k.startswith('new-')}) == AUDIT,
               'audit fixture or answer mismatch')
    pt.require(pt.seal(inputs) == MAZE_FIXTURES, 'changed maze input or answer')
    for k, order in layouts(True).items():
        if isinstance(order, list):
            pt.require(inputs[k]['stdout'] == plan['cases'][AFTER]['stdout'], 'changed answer on permutation')
    tools = dict(plan['tools'], **{'protocol.py': pt.digest(day_protocol())})
    rng = Random(2026121630)
    for block in range(BLOCKS):
        rng.shuffle(keys)
        for key in keys:
            cases = {name: dict(plan['cases'][name], **inputs[key]) for name in (AFTER, PEER)}
            yield f'{block:02}-{key}', key, dict(plan, tools=tools, cases=cases, layout=key,
                                                block=block, rounds=ROUNDS, seed=rng.getrandbits(63))


def with_changes(plan, digests):
    cases = {}
    pt.require(set(digests) == set(plan['cases']), 'incomplete alternative cohort')
    for name, c in plan['cases'].items():
        changed = digests[name]
        pt.require(set(changed) == {'input', 'stdout'} and changed['input'] != c['input'], name)
        canonical = digests[f"{c['day']:02}-short"]
        pt.require(changed['input'] == canonical['input'], 'different input within day')
        if c.get('adapter', 'lines') == 'lines':
            pt.require(changed['stdout'] == canonical['stdout'], 'inconsistent answer')
        cases[name] = dict(c, **changed)
    pt.require(pt.seal(digests) == CHANGED_FIXTURES, 'changed alternate input or answer')
    return dict(plan, cases=cases, seed=2026121629, rounds=CHANGED_ROUNDS, revision=REVISION)


def protocol():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'protocol.py'
        path.write_bytes(day_protocol())
        return runpy.run_path(str(path))


def policy(root):
    (root/'case.sb').write_text(f"""(version 1)
(allow default)
(deny network*)
(deny file-write* (require-not (literal "/dev/null")))
(deny file-read* (subpath "/Users"))
(deny file-read-data (require-all (subpath "/private/tmp") (require-not (subpath {json.dumps(str(root))}))))
""")


def populate(src, dest, p, data, answers):
    for folder in ('input', 'answers'):
        (dest / folder).mkdir()
    for k, h in p['tools'].items():
        if k == 'protocol.py' and 'layout' in p:
            (dest / k).write_bytes(day_protocol())
        else:
            shutil.copyfile(src / k, dest / k)
        pt.require(pt.file_digest(dest / k) == h, 'collector changed')
    for day, raw in data.items():
        (dest / 'input' / str(day)).write_bytes(raw)
    for k, c in p['cases'].items():
        pt.require(pt.digest(data[c['day']]) == c['input'] and pt.digest(answers[k]) == c['stdout'], k)
        pt.require(pt.file_digest(src/k/'solver') == c['exe'], 'changed executable')
        shutil.copytree(src/k, dest/k, symlinks=True)
        (dest/'answers'/k).write_bytes(answers[k])
    write(dest/'plan.json', p)


def replay_plan(src):
    """Allow a fresh run ID only after checking the entire build against the archive."""
    frozen = original(HOME/'original')
    plan = read(src, 'plan.json')
    pt.require(pt.seal(plan) == (src/'pin').read_text().strip(), 'unsealed replay')
    pt.require(plan['run_id'] != frozen['run_id'] and dict(plan, run_id=frozen['run_id']) == frozen,
               'rebuild disagrees with archived trial')
    verify_replay(src, plan)
    return plan


def stage(src, dest, replay=False):
    pt.require(dest.is_relative_to('/private/tmp') and not dest.is_relative_to(src), 'private directory required')
    plan = replay_plan(src) if replay else original(src)
    pt.require(plan['warmups'] == WARMUPS, 'warmup count')
    dest.mkdir(mode=0o700)
    data, answers, digests = {}, {}, {}
    changed = dest / 'changed'
    changed.mkdir()
    reference = runpy.run_path(str(QUAL / 'oracles.py'))['reference']
    for day in range(1, 13):
        key = f'{day:02}-short'
        raw = (src / 'input' / str(day)).read_bytes()
        pt.require(pt.digest(raw) == plan['cases'][key]['input'], key)
        data[day] = make(day, raw, REVISION)
        pt.require(len(raw) == len(data[day]) and data[day] != raw, day)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input'
            path.write_bytes(data[day])
            expected = json.loads(json.dumps(reference(day, path)))
        for k, c in plan['cases'].items():
            if day == c['day']:
                answers[k] = pt.render(day, expected, c.get('adapter', 'lines'))
                digests[k] = dict(input=pt.digest(data[day]), stdout=pt.digest(answers[k]))
        print(day, len(raw), 'bytes, answer changed', digests[key]['stdout'] != plan['cases'][key]['stdout'], flush=True)
    alternate = with_changes(plan, digests)
    populate(src, changed, alternate, data, answers)
    policy(changed)
    (changed/'pin').write_text(pt.seal(alternate)+'\n')
    print('alternate plan', pt.seal(alternate), flush=True)

    root = dest / 'mazes'
    root.mkdir()
    raw = (src/'input/10').read_bytes()
    cases = {k: (i, a) for k, i, a in maze_inputs(raw)}
    inputs = {k: dict(input=pt.digest(i), stdout=pt.digest(a)) for k, (i, a) in cases.items()}
    pt.require(digests[AFTER]['input'] not in {v['input'] for v in inputs.values()}, 'repeated challenge')
    write(root/'inputs.json', inputs)
    schedule_day = protocol()['schedule']
    tasks = {}
    for name, key, p in schedule(plan, inputs):
        next(schedule_day(p))
        folder = root / name
        folder.mkdir()
        data, answer = cases[key]
        populate(src, folder, p, {10: data}, {k: answer for k in p['cases']})
        tasks[name] = pt.seal(p)
    policy(root)
    write(root/'schedule.json', tasks)
    (root/'run.py').write_text(
        'import subprocess, sys\nfor k, pin in ' + repr(list(tasks.items())) +
        ':\n    subprocess.run([sys.executable, "-B", "collect.py", pin], cwd=k, check=True)\n')
    print('maze plans', len(tasks), pt.seal(tasks))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--stage', nargs=2, type=Path, metavar=('ORIGINAL_TRIAL', 'DESTINATION'))
    parser.add_argument('--replay', action='store_true', help='verify a newly staged trial with a fresh run ID')
    args = parser.parse_args()
    if not args.stage:
        parser.error('--stage requires the trial and a new private directory')
    stage(*(p.resolve() for p in args.stage), replay=args.replay)
