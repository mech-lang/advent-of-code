"""Recheck every earlier Day 10 peer panel with the release image."""
from argparse import ArgumentParser
from collections import Counter
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

from panel import HERE, MECH, NIM, PINS, REV, ROOT_DIR, baseline, check_replay, policy, pt, write
from balanced_report import csv_bytes
from focus_report import panel
from focus_study import fixtures, inputs, script, visits

PANELS = {'extra':24, 'holdout':24, 'mazes':50, 'variants':3}


def state(out):
    nonce = (out/'run_id').read_text().strip()
    pt.require(re.fullmatch('[a-f0-9]{32}', nonce), 'invalid run ID')
    pt.require(nonce not in {(HERE/a/'run_id').read_text().strip() for a in REV}, 'reused width ID')
    base = baseline(ROOT_DIR)
    folder = HERE/'release'
    pt.require(pt.file_digest(folder/'builds.json') == PINS['release'], 'changed build')
    build = json.loads((folder/'builds.json').read_bytes())
    check_replay(folder, build)
    case = build['cases'][MECH]
    old = base['cases'][MECH]['build']
    pt.require(dict(case,exe=old['exe'],prebuilt_host_sha256=old['prebuilt_host_sha256']) == old,
               'changed program or settings')
    return dict(base, run_id=nonce, revision=REV['release'], compiler=build['compiler'],
                checks=build['checks']), build['cases']


def schedule(out, save=False):
    releases = state(out)
    cases = fixtures()
    digests = {pair['input'] for key in PANELS for pair in cases[key].values()}
    pt.require(len(digests) == sum(PANELS.values()) == 101, 'different layout inventory')
    plans = [(study,name,p) for study in PANELS for name,p in visits(study,releases)]
    pins = [(study+'/'+name,pt.seal(p)) for study,name,p in plans]
    if save:
        write(out/'schedule.json',dict(pins))
    pt.require(len(plans)==404 and pins==list(json.loads((out/'schedule.json').read_bytes()).items()),
               'different timing schedule')
    return plans


def stage(work, build, trial, private):
    pt.require(work.is_relative_to('/private/tmp') and not work.exists(), 'new private directory required')
    work.mkdir(mode=0o700)
    out, scratch = work/'results', work/'private'
    out.mkdir()
    scratch.mkdir()
    policy(scratch)
    (out/'run_id').write_text(secrets.token_hex(16)+'\n')
    plans = schedule(out, True)
    print('Recomputing reference answers', flush=True)
    data = dict(inputs(private))
    pt.require(len(data) == 105, 'reference input inventory')
    checks = (ROOT_DIR.parent/'field_preflight.py').read_bytes()
    pt.require(checks.count(b'== 34') == 1, 'preflight changed')
    images = {}
    for study in PANELS:
        (out/study).mkdir()
    for study,name,p in plans:
        cwd = scratch/(study+'-'+name)
        (cwd/'input').mkdir(parents=True)
        (cwd/'answers').mkdir()
        raw, answer = data[10,p['layout']]
        (cwd/'input/10').write_bytes(raw)
        for key,case in p['cases'].items():
            pt.require(case['input']==pt.digest(raw) and case['stdout']==pt.digest(answer), 'different case')
            (cwd/'answers'/key).write_bytes(answer)
            if key in images:
                shutil.copytree(images[key],cwd/key,copy_function=os.link,symlinks=True)
            elif key == MECH:
                (cwd/key).mkdir()
                shutil.copy(build/key/'solver',cwd/key/'solver')
            else:
                pt.require(key == NIM, 'unexpected opponent')
                shutil.copytree(trial/key,cwd/key,symlinks=True)
            images.setdefault(key,cwd/key)
            pt.require(pt.file_digest(cwd/key/'solver') == case['exe'], 'different executable')
        for k,sha in p['tools'].items():
            source = script(10) if k=='protocol.py' else (trial/k).read_bytes()
            pt.require(pt.digest(source) == sha, 'different collector')
            (cwd/k).write_bytes(source)
        if not p['block']:
            (cwd/'preflight.py').write_bytes(checks.replace(b'== 34',b'== 2'))
        write(cwd/'plan.json',p)
    print('Staged', len(plans), 'visits', flush=True)


def report(out, save=False):
    schedule(out)
    for study, count in PANELS.items():
        scores, passes = panel(out,study,state(out))
        pt.require(len(scores) == 2*count and len(passes) == 8*count, 'missing results')
        for name,records in [('comparisons',scores),('passes',passes)]:
            file = out/study/(name+'.csv')
            data = csv_bytes(records)
            if save:
                with file.open('xb') as f:
                    f.write(data)
            pt.require(file.read_bytes() == data, 'different table')
        for tag in ('outcome','mirror_outcome','joint_outcome'):
            print(study, tag, dict(Counter(r[tag] for r in scores)))


def collect(work):
    out, scratch = work/'results', work/'private'
    plans = schedule(out)
    for phase, program in [('preflight','preflight.py'),('samples','collect.py')]:
        for study in PANELS:
            print(phase, study, flush=True)
            with (out/study/(phase+'.ndjson')).open('xb') as f:
                for label, name, p in plans:
                    if study!=label or (phase=='preflight' and p['block']):
                        continue
                    subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,
                                    '-B',program,pt.seal(p)],cwd=scratch/(study+'-'+name),stdout=f,check=True)
    report(out,save=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--stage',type=Path,nargs=4,metavar=('WORK','BUILD','TRIAL','PRIVATE'))
    action.add_argument('--collect',type=Path)
    args = parser.parse_args()
    if args.stage:
        stage(*(p.resolve() for p in args.stage))
    elif args.collect:
        collect(args.collect.resolve())
    else:
        report(HERE/'prior-mazes')
