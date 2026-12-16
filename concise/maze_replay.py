"""A single independent blocked replay of all eight generated product-search inputs."""

from argparse import ArgumentParser
from collections import defaultdict
import csv
import io
from itertools import islice
import json
from math import sqrt
from pathlib import Path
from random import Random
import runpy
import shutil
from statistics import median
from tempfile import TemporaryDirectory

from order_study import AFTER, CHALLENGE, FRONTIER_SEAL, PEER, WARMUPS, day_protocol, pt

HERE = CHALLENGE / 'replay'
BLOCKS, ROUNDS, SEED = 32, 32, 2026121622
FAMILY = 52 + 44 + 16


def schedule():
    previous = json.loads((CHALLENGE / 'plans.json').read_bytes())
    pt.require(pt.seal(previous) == FRONTIER_SEAL, 'unrecognized challenge')
    keys = sorted(k for k in previous if k.startswith('trees-'))
    pt.require(len(keys) == 8, 'incomplete list of generated rooms')
    random = Random(SEED)
    for block in range(BLOCKS):
        random.shuffle(keys)
        for k in keys:
            p = dict(previous[k], seed=random.getrandbits(63), rounds=ROUNDS, warmups=WARMUPS)
            pt.require(set(p['cases']) == {AFTER, PEER}, 'wrong pair')
            yield f'{block:02}-{k}', k, p


def manifest():
    return {key: pt.seal(plan) for key, _, plan in schedule()}


def stage(folder, inputs):
    pt.require(folder.is_relative_to('/private/tmp') and folder.parent.is_dir(), 'private directory required')
    folder.mkdir(mode=0o700)
    pins = manifest()
    # Check admission under the real collector rules before staging a single block.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'protocol.py'
        path.write_bytes(day_protocol())
        admitted = runpy.run_path(str(path))['schedule']
        for _, _, plan in schedule():
            next(admitted(plan))
    pt.require(len(set(pins.values())) == 8 * BLOCKS, 'repeated plan')
    for key, layout, plan in schedule():
        root = folder / key
        original = inputs / layout
        for name, digest in plan['tools'].items():
            pt.require(Path(name).name == name and pt.file_digest(original / name) == digest,
                       'changed collector')
        shutil.copytree(original, root, symlinks=True)
        (root / 'plan.json').write_text(json.dumps(plan))
    (folder / 'case.sb').write_text(f"""(version 1)
(allow default)
(deny network*)
(deny file-write* (require-not (literal "/dev/null")))
(deny file-read* (subpath "/Users"))
(deny file-read-data (require-all (subpath "/private/tmp") (require-not (subpath {json.dumps(str(folder))}))))
""")
    (folder / 'run.py').write_text('import subprocess, sys\nfor k, pin in ' + repr(list(pins.items())) +
        ':\n    subprocess.run([sys.executable, "-B", "collect.py", pin], cwd=k, check=True)\n')
    (folder / 'schedule.json').write_text(json.dumps(pins, indent=2) + '\n')
    print('schedule', pt.seal(pins))


def report(folder):
    if folder.resolve() == HERE:
        checksum = '8ba9f19cac823aa453dcbd20080106eeceaa6594a61f340c248bd9a22b257d0d'
        pt.require(pt.file_digest(folder / 'samples.ndjson') == checksum, 'changed replay sample stream')
    pins = json.loads((folder / 'schedule.json').read_bytes())
    pt.require(list(pins.items()) == list(manifest().items()), 'different schedule')
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'protocol.py'
        path.write_bytes(day_protocol())
        verify = runpy.run_path(str(path))['verify_samples']
    measured, blocks = defaultdict(list), defaultdict(list)
    size = (ROUNDS + WARMUPS) * len(pt.WINDOWS) * 2
    with (folder / 'samples.ndjson').open('rb') as stream:
        for key, layout, plan in schedule():
            pt.require(pt.digest(day_protocol()) == plan['tools']['protocol.py'], 'protocol change')
            obs = verify(plan, map(json.loads, islice(stream, size)), pins[key])
            for w in pt.WINDOWS:
                for arm in (AFTER, PEER):
                    measured[layout, w, arm].extend(obs[arm, w])
                ratios = [a / b for a, b in zip(obs[AFTER, w], obs[PEER, w], strict=True)]
                blocks[layout, w].append(median(ratios))
        pt.require(not stream.read(1), 'unexpected extra measurements')
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(['layout', 'window', 'mech_ns', 'nim_ns', 'median_ratio',
                     'low', 'paired', 'high', 'mirrored_low', 'mirrored', 'mirrored_high',
                     'block_low', 'block_median', 'block_high'])
    for layout, w in sorted(blocks):
        a, b = (measured[layout, w, arm] for arm in (AFTER, PEER))
        ratios = [x / y for x, y in zip(a, b, strict=True)]
        mirrored = [sqrt(x * y) for x, y in zip(ratios[::2], ratios[1::2], strict=True)]
        pt.require(len(ratios) == ROUNDS * BLOCKS and len(blocks[layout, w]) == BLOCKS, 'incomplete sample')
        writer.writerow([layout, w, median(a), median(b), median(a) / median(b),
                         *pt.interval(ratios, FAMILY), *pt.interval(mirrored, FAMILY),
                         *pt.interval(blocks[layout, w], FAMILY)])
    table = buf.getvalue()
    if folder.resolve() == HERE:
        pt.require((folder / 'comparisons.csv').read_text() == table, 'changed replay summary')
    return table


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('--stage', type=Path, nargs=2, metavar=('DESTINATION', 'STAGED_CHALLENGE'))
    cli.add_argument('--report', type=Path, default=HERE)
    args = cli.parse_args()
    if args.stage:
        stage(*(p.resolve() for p in args.stage))
    else:
        print(report(args.report), end='')
