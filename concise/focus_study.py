"""Rebuild the paired study on the pinned 2026 fixtures. Stage only in private scratch."""
from argparse import ArgumentParser
from pathlib import Path
from random import Random
import os
import re
import secrets
import shutil
import subprocess
import sys

from balanced_study import ROOT, ROOT_DIR, WARMUPS, check_plan, policy, pt, read, write
from check_layouts import audit_fixtures, cases
from evidence import check_replay
from field_study import ORACLE, QUAL, day_protocol

FROZEN = ROOT/'concise/focus'
REVISION = '5e55032c12fded16e461f6a33a9eb8586848b061'
BUILD = '30f40a8a6d6116e2f314046470012be5116fc8d879df7c085ea72820025a4359'
# day, opponent, shuffle seed, passes, rounds per visit, simultaneous family
PANELS = {
    'extra':   (10, 'p28', 2026121681, 4, 32, 48),
    'day8':     (8, 'p24', 2026121682, 8, 256, 44),
    'holdout': (10, 'p28', 2026121683, 4, 32, 48),
    'control': (10, 'previous', 2026121684, 4, 32, 2),
    'mazes':   (10, 'p28', 2026121685, 4, 32, 100),
    'text':     (8, 'previous', 2026121686, 8, 256, 44),
    'variants':(10, 'p28', 2026121687, 4, 32, 44),
}
WILSON = 'wilson-9318045225968458554'


def script(day):
    # Same schedule, restricted to a single day. No output or timer changes.
    code = day_protocol()
    pt.require(code.count(b'set(groups) == {10}') == 1, 'schedule changed')
    return code.replace(b'set(groups) == {10}', f'set(groups) == {{{day}}}'.encode())


def fixtures():
    # Also verifies the original and extended input + oracle manifests.
    extra, holdout = audit_fixtures()
    fixed = read(ROOT_DIR, 'inputs.json')
    daily = fixed['daily']
    for group in daily.values():
        for d, key in [(8, 'p24'), (10, 'p28')]:
            pt.require(group[f'{d:02}-short'] == group[key], 'inconsistent peer oracle')
    eight = {k: v['08-short'] for k, v in daily.items()}
    return dict(extra=extra, day8=eight, holdout=holdout, control={WILSON: extra[WILSON]},
                mazes=fixed['mazes'], text=eight,
                variants={k: v['10-short'] for k, v in daily.items() if k != 'original'})


def inputs(root):
    import runpy
    path = QUAL.parent/'day-10/reference.py'
    pt.require(pt.file_digest(path) == ORACLE, 'reference changed')
    solve = runpy.run_path(str(path))['solve']
    for label, raw, expected in cases(root):
        answer = pt.render(10, list(solve(raw)))
        pt.require(pt.digest(answer) == expected, 'reference mismatch ' + label)
        yield (10, label), (raw, answer)
    for label, pair in fixtures()['day8'].items():
        folder = root/'daily'/label
        raw = (folder/'input/8').read_bytes()
        answer = (folder/'answers/08-short').read_bytes()
        pt.require(dict(input=pt.digest(raw), stdout=pt.digest(answer)) == pair, 'changed ' + label)
        yield (8, label), (raw, answer)


def validated(root):
    baseline = check_plan(ROOT_DIR)
    report = read(root, 'builds.json')
    pt.require(pt.seal(report) == BUILD, 'build changed')
    check_replay(root, report)
    for key, new in report['cases'].items():
        old = baseline['cases'][key]['build']
        pt.require(dict(new, exe=old['exe'], prebuilt_host_sha256=old['prebuilt_host_sha256']) == old,
                   'unexpected change to source, settings or program object ' + key)
    nonce = (root/'run_id').read_text().strip()
    pt.require(re.fullmatch('[0-9a-f]{32}', nonce) and nonce != baseline['run_id'], 'invalid run ID')
    return dict(baseline, run_id=nonce, revision=REVISION, compiler=report['compiler'],
                checks=report['checks']), report['cases']


def visits(study, state):
    base, built = state
    day, peer, seed, passes, rounds, _ = PANELS[study]
    key = f'{day:02}-short'
    new = dict(base['cases'][key], build=built[key], exe=built[key]['exe'])
    if peer == 'previous':
        old = read(ROOT_DIR, 'plan.json')
        other = dict(old['cases'][key], key=peer)
        base = dict(base, previous_compiler=old['compiler'], previous_checks=old['checks'])
    else:
        other = base['cases'][peer]
    tools = dict(base['tools'], **{'protocol.py': pt.digest(script(day))})
    pairs = fixtures()[study]
    labels, rng = sorted(pairs), Random(seed)
    for block in range(passes):
        rng.shuffle(labels)
        for label in labels:
            pair = pairs[label]
            programs = {key: dict(new, **pair), peer: dict(other, **pair)}
            plan = dict(base, study=study, block=block, layout=label, seed=rng.getrandbits(63),
                        warmups=WARMUPS, rounds=rounds, tools=tools, cases=programs)
            yield f'{block:02}-{label}', plan


def stage(root, trial, build, private):
    pt.require(root.is_relative_to('/private/tmp'), 'private scratch required')
    check_plan(trial)
    root.mkdir(mode=0o700)
    for name in ('builds.json', 'checks.txt'):
        shutil.copyfile(build/name, root/name)
    (root/'run_id').write_text(secrets.token_hex(16) + '\n')
    state = validated(root)
    data = dict(inputs(private))
    pt.require(len(data) == 105, 'missing fixtures')
    checks = (ROOT/'concise/field_preflight.py').read_bytes()
    pt.require(checks.count(b'== 34') == 1, 'unexpected preflight')
    for study, (day, *_) in PANELS.items():
        panel = root/study
        panel.mkdir()
        policy(panel)
        images = {}
        for name, plan in visits(study, state):
            folder = panel/name
            (folder/'input').mkdir(parents=True)
            (folder/'answers').mkdir()
            raw, answer = data[day, plan['layout']]
            (folder/'input'/str(day)).write_bytes(raw)
            for tool, sha in plan['tools'].items():
                dest = folder/tool
                if tool == 'protocol.py':
                    dest.write_bytes(script(day))
                else:
                    shutil.copyfile(trial/tool, dest)
                pt.require(pt.file_digest(dest) == sha, 'changed collector')
            for key, case in plan['cases'].items():
                pt.require(pt.digest(raw) == case['input'] and pt.digest(answer) == case['stdout'],
                           'changed input or output ' + name)
                (folder/'answers'/key).write_bytes(answer)
                if key in images:
                    shutil.copytree(images[key], folder/key, symlinks=True, copy_function=os.link)
                elif key.endswith('-short'):
                    (folder/key).mkdir()
                    shutil.copy(build/key/'solver', folder/key/'solver')
                else:
                    src = trial/(f'{day:02}-short' if key == 'previous' else key)
                    shutil.copytree(src, folder/key, symlinks=True)
                images.setdefault(key, folder/key)
                pt.require(pt.file_digest(folder/key/'solver') == case['exe'], 'wrong executable')
            write(folder/'plan.json', plan)
            if not plan['block']:
                (folder/'preflight.py').write_bytes(checks.replace(b'== 34', b'== 2'))
        print('Staged', study, flush=True)


def collect(root):
    state = validated(root)
    for phase in ('preflight', 'samples'):
        for study in PANELS:
            panel = root/study
            print(phase, study, flush=True)
            # The sandbox denies writes. Only the supervisor opens output files.
            with (panel/f'{phase}.ndjson').open('xb') as stream:
                for name, plan in visits(study, state):
                    if phase == 'preflight' and plan['block']:
                        continue
                    folder = panel/name
                    pin = pt.seal(plan)
                    pt.require(pt.seal(read(folder, 'plan.json')) == pin, 'changed plan')
                    runner = 'preflight.py' if phase == 'preflight' else 'collect.py'
                    subprocess.run(['sandbox-exec', '-f', '../case.sb', sys.executable, '-B', runner, pin],
                                   cwd=folder, check=True, stdout=stream)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=lambda p: Path(p).resolve())
    parser.add_argument('--stage', nargs=3, type=Path, metavar=('BASE_TRIAL', 'BUILD', 'PRIVATE'))
    args = parser.parse_args()
    if args.stage:
        stage(args.root, *args.stage)
    else:
        collect(args.root)
