"""Recompute all inputs and expected stdout in a private directory. Never publish the bytes."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from math import prod
from pathlib import Path
import runpy

from balanced_extensions import extensions
from field_study import (AFTER, QUAL, REVISION, make, maze_inputs, pt, read,
                         schedule, with_changes, write)
from reserved import RESERVED, fresh

EXTRA = 'bdb8d12b6b08ef66ce99dbc0699f8dc14d9ae7987dd93e1cbe43a76782153ce3'
BASE = '3270edea189b6d2bcc752ad7ce50d82f866e3908828444591c9a362d8a6f6109'
DAYS = ('original', 'changed', *RESERVED)


def baseline(src):
    p = read(src, 'plan.json')
    pt.require(pt.seal(dict(p, run_id=None)) == BASE, 'another program, protocol, environment or original fixture')
    pt.require(pt.seal(p) == (src/'pin').read_text().strip(), 'unsealed trial')
    return p


def pair(raw, answer):
    return dict(input=pt.digest(raw), stdout=pt.digest(answer))


def compute(src, dest):
    p = baseline(src)
    reference = runpy.run_path(str(QUAL/'oracles.py'))['reference']
    workshop = runpy.run_path(str(QUAL.parent/'day-12/reference.py'))['solve']
    inputs = {}
    for label in DAYS:
        folder = dest/'daily'/label
        (folder/'input').mkdir(parents=True)
        (folder/'answers').mkdir()
        digs = {}
        for d in range(1, 13):
            raw = (src/'input'/str(d)).read_bytes()
            new = raw if label == 'original' else (make(d, raw, REVISION) if label == 'changed'
                                                   else fresh(d, raw, label))
            path = folder/'input'/str(d)
            path.write_bytes(new)
            short = f'{d:02}-short'
            pt.require(len(new) == len(raw) and pt.digest(new) not in
                       {day[short]['input'] for day in inputs.values()}, f'repeated or resized input {d}')
            if d == 12:
                length, error = workshop(path)
                pt.require(error is None, 'additional connected doorways')
                answers = [length]
            else:
                answers = json.loads(json.dumps(reference(d, path)))
            for k, case in p['cases'].items():
                if case['day'] != d:
                    continue
                out = pt.render(d, answers, case.get('adapter', 'lines'))
                digs[k] = pair(new, out)
                (folder/'answers'/k).write_bytes(out)
                if label == 'original':
                    pt.require(all(v == case[f] for f,v in digs[k].items()), 'original mismatch ' + k)
            print(label, d, len(new), 'changed answer', digs[short]['stdout'] != p['cases'][short]['stdout'], flush=True)
        if label == 'changed':
            with_changes(p, digs)
        inputs[label] = digs
    raw = (src/'input/10').read_bytes()
    region = lru_cache(None)(runpy.run_path(str(QUAL.parent/'day-10/reference.py'))['solve'])

    def additional():
        for k, data in extensions(raw):
            parts = data.rstrip(b'\n').split(b'\n\n')
            pt.require(len(parts) == 5, 'region count')
            yield k, data, pt.render(10, [prod(v) for v in zip(*map(region, parts), strict=True)])

    manifest = dict(daily=inputs)
    for kind, generator in [('mazes', maze_inputs(raw)), ('extra', additional())]:
        records = {}
        for k, data, answer in generator:
            folder = dest/kind/k
            folder.mkdir(parents=True)
            (folder/'input').write_bytes(data)
            (folder/'answer').write_bytes(answer)
            records[k] = pair(data, answer)
        if kind == 'mazes':
            next(schedule(p, records))
        else:
            pt.require(pt.seal(records) == EXTRA, 'independent layouts changed')
        manifest[kind] = records
        print(kind, len(records), pt.seal(records), flush=True)
    combined = {r['input'] for k in ('mazes','extra') for r in manifest[k].values()}
    combined.update(inputs[d][AFTER]['input'] for d in DAYS)
    pt.require(len(combined) == 77, 'duplicate layout outside the original permutation')
    write(dest/'inputs.json', manifest)
    print('inputs and outputs', pt.seal(manifest), flush=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('src', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    target = args.dest.resolve()
    pt.require(target.is_relative_to('/private/tmp'), 'private scratch required')
    target.mkdir(mode=0o700)
    compute(args.src.resolve(), target)
