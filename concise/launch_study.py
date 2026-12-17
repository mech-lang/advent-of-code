"""Reproduce both Day 8 launch orders with two host revisions and one common C executable."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import os
import re
import secrets
import shutil
import subprocess
import sys

from balanced_study import ROOT, WARMUPS, check_plan, policy, pt, read, write
from evidence import check_replay
from focus_study import FROZEN, fixtures, script, validated

ARCHIVE = ROOT / 'concise/launch'
REVISION = 'bc98d2743064b1735a406ef5d2c210c7c998d584'
BUILD = '82a1a272f08c6785bef24b294cf38af37b2a8dfc29e2d340066b4a8a4a0e83e3'
KEY, PEER = '08-short', 'p24'
BLOCKS, ROUNDS, SEED = 16, 256, 2026121697
ARMS = ('before', 'after')
SCHEDULE = '1f89b56d3d4e5fce8a39965b214c4a2298ab7b0576cca455c2ff2310c34051b7'


def plans(root):
    base, old = validated(FROZEN)
    report = read(root, 'builds.json')
    pt.require(pt.seal(report) == BUILD, 'unexpected compiler or solver')
    check_replay(root, report)
    for key, changed in report['cases'].items():
        original = old[key]
        pt.require(dict(changed, exe=original['exe'],
                        prebuilt_host_sha256=original['prebuilt_host_sha256']) == original,
                   'changed program, configuration or object')
    nonce = (root/'run_id').read_text().strip()
    pt.require(re.fullmatch('[a-f0-9]{32}', nonce) and nonce != base['run_id'], 'invalid run ID')
    tools = dict(base['tools'], **{'protocol.py': pt.digest(script(8))})
    before = dict(base, run_id=nonce, tools=tools, rounds=ROUNDS, warmups=WARMUPS)
    after = dict(before, revision=REVISION, compiler=report['compiler'], checks=report['checks'])
    fixed = fixtures()['day8']
    rng = Random(SEED)
    visits = []
    for block in range(BLOCKS):
        labels = sorted(fixed)
        rng.shuffle(labels)
        for label in labels:
            seed = rng.getrandbits(63)
            # Match the entire order within a visit. Counterbalance which
            # compiler runs first for each input over adjacent passes.
            sequence = ARMS if (block + sorted(fixed).index(label)) % 2 == 0 else ARMS[::-1]
            for arm in sequence:
                settings, build = (before, old[KEY]) if arm == 'before' else (after, report['cases'][KEY])
                mech = dict(base['cases'][KEY], exe=build['exe'], build=build)
                cases = {KEY: dict(mech, **fixed[label]), PEER: dict(base['cases'][PEER], **fixed[label])}
                plan = dict(settings, study=arm, block=block, layout=label, cases=cases, seed=seed)
                visits.append((f'{len(visits):03}', plan))
    pt.require(pt.seal([(v, pt.seal(dict(p, run_id=None))) for v, p in visits]) == SCHEDULE,
               'changed workload, answer, build, or measurement schedule')
    return visits


def stage(root, trial, before, after, inputs, *, visits=plans, protocol=None):
    pt.require(root.is_relative_to('/private/tmp'), 'private scratch required')
    check_plan(trial)
    root.mkdir(mode=0o700)
    policy(root)
    for name in ('builds.json', 'checks.txt'):
        shutil.copyfile(after/name, root/name)
    (root/'run_id').write_text(secrets.token_hex(16) + '\n')
    preflight = (ROOT/'concise/field_preflight.py').read_bytes()
    pt.require(preflight.count(b'== 34') == 1, 'unexpected preflight')
    images = {}
    for visit, plan in visits(root):
        folder = root/visit
        (folder/'input').mkdir(parents=True)
        (folder/'answers').mkdir()
        original = inputs/'daily'/plan['layout']
        data = (original/'input/8').read_bytes()
        expected = (original/'answers'/KEY).read_bytes()
        (folder/'input/8').write_bytes(data)
        for key, case in plan['cases'].items():
            pt.require(pt.digest(data) == case['input'] and pt.digest(expected) == case['stdout'],
                       'changed input or expected answer')
            (folder/'answers'/key).write_bytes(expected)
            # Self comparisons require distinct executable paths, too.
            image = (case['exe'], key)
            if image in images:
                shutil.copytree(images[image], folder/key, symlinks=True, copy_function=os.link)
            elif case['lang'] == 'C':
                shutil.copytree(trial/PEER, folder/key, symlinks=True)
            else:
                (folder/key).mkdir()
                source = before if plan['study'] == 'before' else after
                shutil.copy(source/KEY/'solver', folder/key/'solver')
            images.setdefault(image, folder/key)
            pt.require(pt.file_digest(folder/key/'solver') == case['exe'], 'image mismatch')
        for tool, sha in plan['tools'].items():
            target = folder/tool
            if tool == 'protocol.py':
                target.write_bytes(protocol(plan) if protocol else script(8))
            else:
                shutil.copyfile(trial/tool, target)
            pt.require(pt.file_digest(target) == sha, 'tool mismatch')
        if not plan['block']:
            (folder/'preflight.py').write_bytes(preflight.replace(b'== 34', b'== 2'))
        write(folder/'plan.json', plan)


def collect(root, *, schedule=plans):
    visits = schedule(root)
    for phase, runner in [('preflight', 'preflight.py'), ('samples', 'collect.py')]:
        with (root/f'{phase}.ndjson').open('xb') as out:
            for visit, plan in visits:
                if phase == 'preflight' and plan['block']:
                    continue
                folder = root/visit
                pin = pt.seal(plan)
                pt.require(pt.seal(read(folder, 'plan.json')) == pin, 'changed visit')
                print(phase, visit, plan['study'], plan['layout'], flush=True)
                subprocess.run(['sandbox-exec', '-f', '../case.sb', sys.executable, '-B', runner, pin],
                               cwd=folder, check=True, stdout=out)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=lambda p: Path(p).resolve())
    parser.add_argument('--stage', nargs=4, type=Path, metavar=('BASE_TRIAL', 'BEFORE', 'AFTER', 'INPUTS'))
    args = parser.parse_args()
    if args.stage:
        stage(args.root, *args.stage)
    else:
        collect(args.root)
