"""Position controls and I/O diagnostics only. Neither echo command solves the puzzle."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from random import Random
import shutil
from statistics import median
import subprocess
import sys

from balanced_report import csv_bytes, estimates, events
from launch_report import limits
from launch_study import ARCHIVE, KEY, PEER, plans, policy, pt, script

PANELS = {'C-self': ('C', 'C'), 'Mech-self': ('Mech', 'Mech'),
          'stream': ('stream', 'C'), 'passthrough': ('passthrough', 'C')}
IMAGES = {'stream': 'e736ffb488bede84d1d377c6482d7195846e5ef0c583795015d71cfaef8fddd4', 'passthrough': 'fc0ea009f53f95a96ed31d205414381d1b2613e08f82369ffc7e4b6376932c3b'}
DIGEST = '594203d1d2a0d847b6b35e807558f97baf129debc6e25e100e942677c0179fbc'


def panels_for(joint):
    return dict(PANELS, full=('Mech', 'C')) if joint else PANELS


def template(trial):
    return next((v, p) for v, p in plans(trial) if p['study'] == 'after' and p['layout'] == 'original')


def visits(trial, sources, joint=False):
    _, base = template(trial)
    panels = panels_for(joint)
    rng = Random(938472 if joint else 938471)
    for i in range(16 if joint else 8):
        seed = rng.getrandbits(63)
        for tag in rng.sample(sorted(panels), len(panels)):
            cases = {}
            for key, actor in zip(('left', 'peer'), panels[tag], strict=True):
                if actor in ('C', 'Mech'):
                    case = base['cases'][KEY if actor == 'Mech' else PEER]
                else:
                    raw = base['cases'][KEY]['input']
                    case = dict(day=8, lang='C', profile=pt.RETAINED, command=pt.COMMAND, env=pt.ENV,
                                backend='native', stdin_aliases=[], input=raw, stdout=raw,
                                source=pt.file_digest(sources/(actor+'.c')), exe=IMAGES[actor],
                                diagnostic=actor)
                cases[key] = dict(case, key=key)
            yield tag, dict(base, cases=cases, study='order-diagnostic-'+tag, block=i, seed=seed)


def collect(root, trial, sources, joint=False):
    pt.require(root.is_relative_to('/private/tmp'), 'private scratch required')
    root.mkdir(mode=0o700)
    policy(root)
    panels = panels_for(joint)
    vid, _ = template(trial)
    original = trial/vid
    for actor, expected in IMAGES.items():
        target = root/actor/'left'
        target.mkdir(parents=True)
        shutil.copyfile(sources/(actor+'.c'), root/(actor+'.c'))
        subprocess.run(['cc', '-arch', 'arm64', '-mmacosx-version-min=11.0.0', '-Os',
                        '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load,-x,-S,-no_exported_symbols',
                        actor+'.c', '-o', actor+'/left/solver'], check=True, cwd=root)
        (target/'solver').chmod(0o555)
        pt.require(pt.file_digest(target/'solver') == expected, 'different echo image')
    with (root/'records.ndjson').open('xb') as out:
        for tag, plan in visits(trial, root, joint):
            dest = root/tag
            if plan['block'] == 0:
                dest.mkdir(exist_ok=True)
                for name, sha in plan['tools'].items():
                    shutil.copy(original/name, dest/name)
                    pt.require(pt.file_digest(dest/name) == sha, 'changed tool')
                shutil.copytree(original/'input', dest/'input')
                (dest/'answers').mkdir()
                for key, actor in zip(('left', 'peer'), panels[tag], strict=True):
                    if actor in ('Mech', 'C'):
                        role = KEY if actor == 'Mech' else PEER
                        shutil.copytree(original/role, dest/key, symlinks=True)
                        reference = original/'answers'/role
                    else:
                        reference = original/'input/8'
                    shutil.copy(reference, dest/'answers'/key)
            (dest/'plan.json').write_bytes(pt.canonical(plan)+b'\n')
            subprocess.run(['sandbox-exec', '-f', '../case.sb', sys.executable, '-B',
                            'collect.py', pt.seal(plan)], cwd=dest, stdout=out, check=True)


def report(root, trial, joint=False, sources=None):
    ns = {}
    exec(script(8), ns)
    data = defaultdict(list)
    passes = []
    with (root/'records.ndjson').open('rb') as stream:
        for tag, plan in visits(trial, sources or root, joint):
            n = (plan['rounds'] + plan['warmups']) * 4
            order = defaultdict(list)
            values = ns['verify_samples'](plan, events(stream, n, order), pt.seal(plan))
            for w in pt.WINDOWS:
                first = [p == 0 for p in order['left', w]]
                a, b = values['left', w], values['peer', w]
                split, ratios = estimates(a, b, first)
                passes.append(dict(pass_number=plan['block'], control=tag, window=w,
                                   left_first=split['mech_first_paired'], left_second=split['peer_first_paired'],
                                   left_ns=split['mech_ns'], right_ns=split['peer_ns']))
                for early, left, right, ratio in zip(first, a, b, ratios, strict=True):
                    data[tag, w, 'first' if early else 'second'].append((left, right, ratio))
        pt.require(not stream.read(1), 'surplus events')
    result = []
    for (tag, window, position), rows in sorted(data.items()):
        pt.require(len(rows) == (2048 if joint else 1024), 'incomplete control')
        a, b, ratios = zip(*rows, strict=True)
        result.append(dict(control=tag, window=window, left_position=position, n=len(a),
                           left_ns=median(a), right_ns=median(b), **limits(ratios, 20 if joint else 16)))
    pt.require(len(result) == (20 if joint else 16), 'missing control')
    return csv_bytes(result), csv_bytes(passes)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--joint', action='store_true')
    parser.add_argument('--rerun', nargs=2, type=lambda p: Path(p).resolve(), metavar=('ROOT', 'TRIAL'))
    args = parser.parse_args()
    sources = ARCHIVE/'controls'
    if args.rerun:
        root, trial = args.rerun
        collect(root, trial, sources, args.joint)
        output, passes = report(root, trial, args.joint)
        (root/'summary.csv').write_bytes(output)
        (root/'passes.csv').write_bytes(passes)
        print(output.decode(), end='')
    else:
        if args.joint:
            sources = ARCHIVE/'joint'
        digest = 'eaa9b6a553081aec753af29277d879a60ba16fb6f21d718f66902a3c1dbf7534' if args.joint else DIGEST
        pt.require(pt.file_digest(sources/'records.ndjson') == digest, 'changed records')
        output, passes = report(sources, ARCHIVE, args.joint, ARCHIVE/'controls')
        pt.require((sources/'passes.csv').read_bytes() == passes, 'stale passes')
        pt.require((sources/'summary.csv').read_bytes() == output, 'stale controls')
        print(output.decode(), end='')
