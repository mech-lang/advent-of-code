"""Replay the launch experiment and measure carryover with identical program pairs."""
from argparse import ArgumentParser
from pathlib import Path
import re

from evidence import check_replay
import launch_study as previous
from launch_study import KEY, PEER, ROOT, pt, read

ARCHIVE = ROOT / 'concise/windows'
PUBLISHED_ID = 'fb10f639f2371af5be696066ea553d4e'
REVISION = '2b73aed8c4cba55a3af56f956302f53f8154f8b1'
BUILD = '0fbc4e6ed30a453204f5f8538afe111bfecd38f1173ddbf1c0455efe45788fb7'
SCHEDULE = "f1fcf6b602c82910f293199856d354e2b90cebdc7b11cba7818f055819b5dc22"
MODES = ('mixed', 'grouped')
CONTROLS = ('C-self', 'Mech-self')

# A stable partition of the original schedule. Preserve each window's
# complete sequence of pairs, including its warmups. Alternate window order.
GROUP_WINDOWS = b'''

mixed_schedule = schedule

def schedule(plan):
    first = WINDOWS[plan['block'] % 2]
    yield from sorted(mixed_schedule(plan), key=lambda event: event[2] != first)
'''


def protocol(plan):
    pt.require(plan['mode'] in MODES, 'unknown schedule')
    return previous.script(8) + (GROUP_WINDOWS if plan['mode'] == 'grouped' else b'')


def separate_folder(root, archive=ARCHIVE):
    pt.require(not root.resolve().is_relative_to(archive.resolve()), 'separate replay folder required')


def run_id(root):
    if root != ARCHIVE:
        separate_folder(root)
    nonce = (root/'run_id').read_text().strip()
    if root == ARCHIVE:
        pt.require(nonce == PUBLISHED_ID, 'changed publication ID')
    else:
        pt.require(nonce != PUBLISHED_ID, 'reused published run ID')
    return nonce


def make_visits(root):
    nonce = run_id(root)
    old = previous.plans(previous.ARCHIVE)
    report = read(root, 'builds.json')
    pt.require(pt.seal(report) == BUILD, 'unexpected compiler or solver')
    check_replay(root, report)
    original = read(previous.ARCHIVE, 'builds.json')['cases']
    for key, case in report['cases'].items():
        prior = original[key]
        pt.require(dict(case, exe=prior['exe'],
                        prebuilt_host_sha256=prior['prebuilt_host_sha256']) == prior,
                   'changed solver, configuration, or object')
    pt.require(re.fullmatch('[a-f0-9]{32}', nonce) and nonce != old[0][1]['run_id'], 'invalid run ID')
    build = report['cases'][KEY]
    visits = []
    labels = sorted(previous.fixtures()["day8"])
    for i in range(0, len(old), 2):
        # Reuse the previous matched fixture, mirrored orders, visits and seeds.
        _, base = next(item for item in old[i:i+2] if item[1]['study'] == 'after')
        arms = [item[1]['study'] for item in old[i:i+2]]
        block = base['block']
        modes = MODES if (block//2 + labels.index(base["layout"])) % 2 == 0 else MODES[::-1]
        for mode in modes:
            same = list(CONTROLS if block % 2 else CONTROLS[::-1]) if base['layout'] == 'original' else []
            order = arms + same if block % 8 < 4 else same + arms
            for arm in order:
                plan = dict(base, run_id=nonce, mode=mode, study=arm)
                plan['tools'] = dict(base['tools'], **{'protocol.py': pt.digest(protocol(plan))})
                if arm != 'before':
                    mech = dict(base['cases'][KEY], exe=build['exe'], build=build)
                    peer = base['cases'][PEER]
                    left = peer if arm == 'C-self' else mech
                    right = mech if arm == 'Mech-self' else peer
                    cases = {KEY: dict(left, key=KEY), PEER: dict(right, key=PEER)}
                    plan.update(revision=REVISION, compiler=report['compiler'],
                                checks=report['checks'], cases=cases)
                visits.append((f'{len(visits):03}', plan))
    return visits


def digest(visits):
    return pt.seal([(name, pt.seal(dict(plan, run_id=None))) for name, plan in visits])


def plans(root):
    visits = make_visits(root)
    pt.require(digest(visits) == SCHEDULE, 'changed inputs, answers, builds, tools, or schedule')
    return visits


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=lambda p: Path(p).resolve())
    parser.add_argument('--stage', nargs=4, type=Path, metavar=('BASE_TRIAL', 'BEFORE', 'AFTER', 'INPUTS'))
    args = parser.parse_args()
    separate_folder(args.root)
    if args.stage:
        previous.stage(args.root, *args.stage, visits=plans, protocol=protocol)
    else:
        previous.collect(args.root, schedule=plans)
