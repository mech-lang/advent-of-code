"""Compare both individual host edits using the published timing windows and matched orders."""
from argparse import ArgumentParser
import ctypes
import os
import platform
from subprocess import check_output
import sys
from pathlib import Path
from random import Random
import re
import secrets
import shutil

from host_variants import VARIANTS
from window_study import ARCHIVE as WINDOWS, KEY, PEER, plans as prior_plans, previous, pt, read, separate_folder

ARCHIVE = Path(__file__).resolve().parent/'host-effects'
PUBLIC_ID = None  # Reserved once the first archive is published.
PRIMARY = 'b8e7df62f9f58a50b8e252bf786fcc74f5ffede931936126aacf3a5adcf2f976'
BUILD = 'f30cb9397b91e2bec9a07cab009e0c22e24e2495b95cc40e3c5eea0cf7e7b029'
SCHEDULE = '8087f3f8e21ad42c3527b4fce981aa3301411fed8caedc28a5264cda3c367fe1'
SCHEMES = ('neither', 'newline', 'allocator', 'both', 'C')


def worker():
    def value(*command):
        return check_output(command, text=True).strip()
    cache = ctypes.create_string_buffer(16)
    pt.require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'Apple Silicon required')
    pt.require(ctypes.CDLL(None)._dyld_get_shared_cache_uuid(cache), 'missing system identifier')
    return dict(cpu=value('/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'),
                model=value('/usr/sbin/sysctl', '-n', 'hw.model'),
                os_build=value('/usr/bin/sw_vers', '-buildVersion'),
                dyld_uuid=cache.raw.hex(), python=pt.file_digest(sys.executable))


def identity(root):
    if root != ARCHIVE:
        separate_folder(root, ARCHIVE)
        separate_folder(root, WINDOWS)
    token = (root/'run_id').read_text().strip()
    pt.require(re.fullmatch('[a-f0-9]{32}', token) and
               token not in {(folder/'run_id').read_text().strip() for folder in (WINDOWS, previous.ARCHIVE)},
               'invalid or reused run ID')
    pt.require((root == ARCHIVE) == (token == PUBLIC_ID), 'reserved publication ID')
    return token


def suites(root):
    token = identity(root)
    builds = read(root, 'variants.json')
    pt.require(pt.seal(builds) == BUILD, 'changed host build or correctness checks')
    # Retain input order, direction, warmups, oracle, supervisor, C and seeds.
    rng = Random(2026121612)
    for slot, base in prior_plans(WINDOWS):
        if base['study'] != 'after':
            continue
        block = base['block']
        # A balanced four-treatment Latin square, rotated over 16 passes.
        pairs = [(VARIANTS[(block+i)%4], 'C') for i in (0, 1, 3, 2)]
        controls = [(x, x) for x in rng.sample(SCHEMES, len(SCHEMES))]
        panels = pairs+controls if block//4%2 else controls+pairs
        for left, right in panels:
            cases = {}
            for key, arm in ((KEY, left), (PEER, right)):
                if arm == 'C':
                    cases[key] = dict(base['cases'][PEER], key=key)
                else:
                    item = builds[arm]
                    cases[key] = dict(base['cases'][KEY], key=key, exe=item['build']['exe'],
                                      build=item['build'], host_sources=[item['main'], item['process']])
            yield slot, dict(base, run_id=token, cases=cases, study=left if left != right else left+'-self',
                             checks=pt.seal(builds), host_manifest=BUILD)


def freeze(root):
    visits = [(f'{i:04}', slot, plan) for i, (slot, plan) in enumerate(suites(root))]
    seal = pt.seal([(i, v, pt.seal(dict(p, run_id=None))) for i, v, p in visits])
    return visits, seal


def schedule(root, worker_pin=PRIMARY, challenge=None):
    visits, seal = freeze(root)
    pt.require(len(visits) == 1152 and seal == SCHEDULE, 'different schedule, inputs, builds or answers')
    meta = read(root, 'worker.json')
    pt.require(pt.seal(meta) == worker_pin, 'worker identity mismatch')
    pt.require(root != ARCHIVE or worker_pin == PRIMARY, 'unexpected publication worker')
    pt.require(worker_pin == PRIMARY or challenge, 'independent challenge required on a second machine')
    pt.require(not challenge or challenge == identity(root), 'different challenge')
    for _, _, plan in visits:
        # The baseline schedule above is immutable. A replay binds each
        # event to its approved worker, including both collector checks.
        plan.update(worker=meta, python=meta['python'], dyld_uuid=meta['dyld_uuid'])
    return visits


def stage(root, prior, builds, token, worker_pin=PRIMARY):
    pt.require(root.is_relative_to('/private/tmp'), 'private scratch required')
    root.mkdir(mode=0o700)
    previous.policy(root)
    shutil.copyfile(builds/'variants.json', root/'variants.json')
    (root/'worker.json').write_bytes(pt.canonical(worker())+b'\n')
    (root/'run_id').write_text(token+'\n')
    # The ID and build file have to validate before any images are staged.
    visits = schedule(root, worker_pin, token)
    sources = {row['build']['exe']:builds/name/'solver'
               for name, row in read(root, 'variants.json').items()}
    images = {}
    for name, slot, plan in visits:
        source = prior/slot
        dest = root/name
        (dest/'input').mkdir(parents=True)
        (dest/'answers').mkdir()
        data = (source/'input/8').read_bytes()
        (dest/'input/8').write_bytes(data)
        for key, case in plan['cases'].items():
            expected = (source/'answers'/key).read_bytes()
            pt.require(pt.digest(data) == case['input'] and pt.digest(expected) == case['stdout'],
                       'unexpected input or answer')
            (dest/'answers'/key).write_bytes(expected)
            label = key, case['exe']
            if label in images:
                shutil.copytree(images[label], dest/key, copy_function=os.link, symlinks=True)
            elif case['lang'] == 'C':
                shutil.copytree(source/PEER, dest/key, symlinks=True)
            else:
                (dest/key).mkdir()
                shutil.copy(sources[case['exe']], dest/key/'solver')
            images.setdefault(label, dest/key)
            pt.require(pt.file_digest(dest/key/'solver') == case['exe'], 'unexpected program')
        for tool, digest in plan['tools'].items():
            shutil.copyfile(source/tool, dest/tool)
            pt.require(pt.file_digest(dest/tool) == digest, 'changed tool')
        if not plan['block']:
            harness = (previous.ROOT/'concise/field_preflight.py').read_bytes()
            pt.require(harness.count(b'== 34') == 1, 'unexpected preflight')
            (dest/'preflight.py').write_bytes(harness.replace(b'== 34', b'== 2'))
        (dest/'plan.json').write_bytes(pt.canonical(plan))


def collect(root, worker_pin, challenge):
    pt.require(pt.seal(worker()) == worker_pin, 'live worker mismatch')
    def visits(folder):
        return [(name, plan) for name, _, plan in schedule(folder, worker_pin, challenge)]
    previous.collect(root, schedule=visits)


if __name__ == '__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=lambda p:Path(p).resolve())
    parser.add_argument('--identify', action='store_true')
    parser.add_argument('--worker-pin', default=PRIMARY)
    parser.add_argument('--stage', nargs=2, type=Path, metavar=('WINDOW_TRIAL', 'BUILDS'))
    parser.add_argument('--challenge', help='an independent 32-digit lowercase hex run ID')
    args=parser.parse_args()
    if args.identify:
        meta=worker()
        print(pt.canonical(meta).decode(), pt.seal(meta), sep='\n')
    elif not args.root:
        parser.error('specify a private trial directory')
    else:
        separate_folder(args.root, ARCHIVE)
        separate_folder(args.root, WINDOWS)
        pt.require(args.worker_pin == PRIMARY or args.challenge, 'independent challenge required')
        if args.stage:
            stage(args.root, *args.stage, args.challenge or secrets.token_hex(16), args.worker_pin)
        else:
            collect(args.root, args.worker_pin, args.challenge)
