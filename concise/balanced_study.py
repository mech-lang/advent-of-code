"""Stage only a frozen cohort. Input and output pins also apply to independent replays."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import re
import shutil

from balanced_inputs import baseline
from check import ROOT
from evidence import verify_replay
from field_study import (AFTER, HOME, PEER, WARMUPS, day_protocol, original, policy, populate,
                         protocol, pt, read, write)

ROOT_DIR = ROOT/'concise/balanced'
STUDIES = {'daily': (2026121641, 8, 256), 'mazes': (2026121642, 4, 32), 'extra': (2026121643, 4, 32)}
FIXTURES = '476e1dadc46bb621cd4fc5b1b05d4faf3385c28169753fe8121d5fff05923829'
REVISION = '097f77d577c2b1a92e3cd14e9a028cb6c023b95a'
# Ordered visits from 39f6be2, normalized only by removing the run nonce.
VISITS = {
    'daily': '186252b38202da894062755affade0a79ffa64c7fff0ba4c71d0fd628a38f96b',
    'mazes': 'e9430492ce59a643452dabb70a279bc69fac571ee0a9bb2bd741d55b8733e896',
    'extra': 'e9b44aa411b7ff84c40d608c1fe5b34e291a2e4127182e0b257341125a5592b1',
}


def check_plan(folder):
    plan = baseline(folder)
    previous = original(HOME/'original')
    pt.require(re.fullmatch(r'[0-9a-f]{32}', plan['run_id']) and plan['run_id'] != previous['run_id'],
               'missing or reused run ID')
    verify_replay(folder, plan)
    changed = {k for k, c in previous['cases'].items() if plan['cases'][k] != c}
    pt.require(changed == {AFTER}, 'unexpected build change')
    new, old = (p['cases'][AFTER] for p in (plan, previous))
    pt.require(dict(new, build=old['build'], exe=old['exe']) == old, 'different submission')
    for field in ('source', 'path', 'config', 'flags', 'prebuilt_host_sha256', 'backend', 'profile'):
        pt.require(new['build'][field] == old['build'][field], 'changed build settings')
    return plan


def visit_plans(base, fixtures, study):
    pt.require(pt.seal(fixtures) == FIXTURES, 'different input or expected answer')
    visits = list(draws(base, fixtures, study))
    pinned = [(name, pt.seal(dict(p, run_id=None))) for name, _, p in visits]
    pt.require(pt.seal(pinned) == VISITS[study], 'changed visit order or parameters')
    yield from visits


def draws(base, fixtures, study):
    seed, passes, rounds = STUDIES[study]
    rng = Random(seed)
    keys = sorted(fixtures[study])
    tools = dict(base['tools'])
    if study != 'daily':
        tools['protocol.py'] = pt.digest(day_protocol())
    for block in range(passes):
        rng.shuffle(keys)
        for key in keys:
            entry = fixtures[study][key]
            overlays = entry if study == 'daily' else {name: entry for name in (AFTER, PEER)}
            cases = {name: dict(base['cases'][name], **updates) for name, updates in overlays.items()}
            plan = dict(base, cases=cases, seed=rng.getrandbits(63), tools=tools, revision=REVISION,
                        study=study, block=block, rounds=rounds, warmups=WARMUPS)
            plan['dataset' if study == 'daily' else 'layout'] = key
            yield f'{block:02}-{key}', key, plan


def stage(src, inputs, dest):
    pt.require(dest.is_relative_to('/private/tmp') and not dest.is_relative_to(src), 'private scratch required')
    plan = check_plan(src)
    fixtures = read(inputs, 'inputs.json')
    pt.require(pt.seal(fixtures) == FIXTURES, 'different input or expected answer')
    dest.mkdir(mode=0o700)
    write(dest/'inputs.json', fixtures)
    for name in ('plan.json', 'pin', 'checks.txt'):
        shutil.copyfile(src/name, dest/name)
    for study in STUDIES:
        root = dest/study
        root.mkdir()
        policy(root)
        tasks = {}
        schedule = pt.schedule if study == 'daily' else protocol()['schedule']
        for folder, key, visit in visit_plans(plan, fixtures, study):
            next(schedule(visit))
            path = root/folder
            path.mkdir()
            fixture = inputs/study/key
            if study == 'daily':
                data = {d: (fixture/'input'/str(d)).read_bytes() for d in range(1, 13)}
                answers = {k: (fixture/'answers'/k).read_bytes() for k in visit['cases']}
                if visit['block'] == 0:
                    shutil.copyfile(ROOT/'concise/field_preflight.py', path/'field_preflight.py')
            else:
                data = {10: (fixture/'input').read_bytes()}
                answers = {k: (fixture/'answer').read_bytes() for k in visit['cases']}
            populate(src, path, visit, data, answers)
            tasks[folder] = pt.seal(visit)
        write(root/'schedule.json', tasks)
        script = ('import subprocess, sys\nfor k, pin in ' + repr(list(tasks.items())) +
                  ':\n    subprocess.run([sys.executable, "-B", "collect.py", pin], cwd=k, check=True)\n')
        (root/'run.py').write_text(script)
        print(study, len(tasks), pt.seal(tasks), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('src', type=Path)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    stage(args.src.resolve(), args.inputs.resolve(), args.dest.resolve())
