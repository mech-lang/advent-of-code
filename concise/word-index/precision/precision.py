"""Higher precision replication of the unchanged bounds release, one fixed sample count."""
import argparse
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'bounds'
sys.path.insert(0, str(BASE))
import release_panel as base
from release_panel import replay, pt, prior
from score import checked

PANELS = tuple(f'p{i:02d}' for i in range(1, 9))
PINS = ('id.json', 'schedule.json', 'builds.json', 'checks.txt')
SCHEDULE = '0083e44a9c8caef8a17359a145cd296d5712d49c52e97aa0d5be51fc30473f4b'
FAMILY = 352
BLOCK = 32
COUNT = 1024 * len(PANELS)
require = pt.require


def seed(panel, label):
    require(panel in PANELS, 'unknown panel')
    source = f'm1-advent-precision-v1/{SCHEDULE}/{panel}/{label}'
    return int.from_bytes(hashlib.sha256(source.encode('ascii')).digest()[:8], 'big')


def configure():
    require(pt.file_digest(BASE/'schedule.json') == SCHEDULE, 'bounds schedule')
    base.configure()
    controls = replay.schedule(BASE)
    original = replay.plans
    pins = prior.read(BASE/'schedule.json')
    uid = prior.read(BASE/'id.json')['run']
    require(len({seed(panel, name) for panel in PANELS for name,_ in controls}) == 256, 'duplicate seed')

    def plans(folder):
        # Stage and fresh verification allow a new ID. No old evidence is eligible.
        number = folder.parent.name
        require(folder.name == 'results' and number in PANELS, 'invalid panel folder')
        for (name, source), (label, plan) in zip(controls, original(folder), strict=True):
            require(label == name and pt.seal(source) == pins[label] and uid != plan['run_id']
                    and plan == dict(source, run_id=plan['run_id']), 'changed frozen protocol')
            yield label, dict(plan, seed=seed(number, label))
    replay.plans = plans


def panel_set(root):
    require({p.name for p in root.iterdir() if p.is_dir() and p.name.startswith('p')} == set(PANELS),
            'incomplete or extra panel')
    runs = set()
    for panel in PANELS:
        out = root/panel/'results'
        uid = prior.read(out/'id.json')['run']
        require(uid not in runs, 'duplicate run identifier')
        runs.add(uid)
        replay.schedule(out)
    return sorted(runs)


def stage(args):
    require(args.work.is_relative_to('/private/tmp'), 'use private scratch')
    args.work.mkdir(mode=0o700)
    for panel in PANELS:
        base.stage(args.work/panel, args.build, args.trial, args.private)
    print('staged', panel_set(args.work))


def sealed(root, archive):
    panel_set(root)
    panel_set(archive)
    for name in PANELS:
        for file in PINS:
            rel = Path(name)/'results'/file
            require((root/rel).read_bytes() == (archive/rel).read_bytes(), 'different pin '+str(rel))


def same_bytes(raw, compressed):
    with raw.open('rb') as a, gzip.open(compressed,'rb') as b:
        while True:
            page = a.read(1048576)
            require(page == b.read(1048576), 'incomplete gzip archive')
            if not page:
                return


def run(root, archive, name):
    require(root.is_relative_to('/private/tmp') and root != archive, 'private scratch')
    sealed(root, archive)
    for other in PANELS:
        out = root/other/'results'
        if other < name:
            require((out/'by-order.csv').is_file(), 'unfinished prior panel')
        else:
            require(not any((out/f).exists() for f in ('preflight.ndjson','samples.ndjson','samples.ndjson.gz')),
                    'cannot repeat or reorder panels')
    # Same supervisor, subprocess commands, warmups, checks and archive as the reference.
    replay.collect(root/name)
    out = root/name/'results'
    plain = out/'samples.ndjson'
    same_bytes(plain, out/'samples.ndjson.gz')
    plain.unlink()  # only this run's verified, redundant, uncompressed staging copy


def tables(all_samples):
    require(len(all_samples) == FAMILY//2, 'incomplete series')
    peer_rows, orders = [], []
    windows = defaultdict(list)
    for (dataset, day, window, peer), series in sorted(all_samples.items()):
        a, b, first = series
        require(len(first) == COUNT*2 and all(type(x) is bool for x in first), 'incomplete split')
        stats, ratios = replay.estimates(a, b, first)
        meta = dict(dataset=dataset, day=day, window=window, peer=peer)
        peer_rows.append(dict(**meta, **stats))
        for early, order in ((True,'mech_first'), (False,'peer_first')):
            values = [x for x, t in zip(ratios, first, strict=True) if t == early]
            require(len(values) == COUNT, 'uneven order')
            grouped = [median(values[i:i+BLOCK]) for i in range(0,COUNT,BLOCK)]
            row = dict(**meta, order=order)
            for prefix, seq in (('',values), ('group_',grouped)):
                low, mid, high = replay.interval(seq, FAMILY)
                row.update({prefix+'low':low, prefix+'median':mid, prefix+'high':high})
                row[prefix+'outcome'] = prior.status([row], prefix)
            orders.append(row)
            windows[dataset,day,window].append(row)
    require(len(orders)==FAMILY and len(windows)==96,'missing comparison')
    rows = []
    for (dataset,day,window), cases in sorted(windows.items()):
        both = [x[prefix+'high'] for x in cases for prefix in ('','group_')]
        clear_loss = any(min(c['low'],c['group_low'])>1 for c in cases)
        rows.append(dict(dataset=dataset,day=day,window=window,orders=len(cases),
                         worst_upper=max(both),decision='win' if max(both)<1 else 'loss' if clear_loss else 'open'))
    return {'by-order.csv':orders,'by-peer.csv':peer_rows,'by-window.csv':rows}


def report(root, save=False):
    print('panels', panel_set(root),flush=True)
    pool = defaultdict(lambda:([],[],[]))
    individual = []
    for panel in PANELS:
        out = root/panel/'results'
        samples, visits = replay.observations(out)
        for file, rows in prior.results(samples, visits).items():
            require((out/file).read_bytes() == replay.csv_bytes(rows), 'changed result '+file)
        for key, v in samples.items():
            for dst, src in zip(pool[key],v,strict=True):
                dst.extend(src)
        verdict = Counter(x[1] for x in checked(out).values())
        individual.append(dict(panel=panel, **{k:verdict[k] for k in ('win','open','loss')}))
        print(panel, dict(verdict), flush=True)
        del samples, visits
    product = tables(pool)
    product['panels.csv'] = individual
    for file, rows in product.items():
        data = replay.csv_bytes(rows)
        if save:
            with (root/file).open('xb') as f:
                f.write(data)
        require(data == (root/file).read_bytes(), 'altered result '+file)
    print('fixed sample', Counter((r['window'], status) for r,status in checked(root).values()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('task', choices=('stage','pins','run','report','check'))
    p.add_argument('work', type=lambda v:Path(v).resolve())
    p.add_argument('--panel',choices=PANELS)
    p.add_argument('--archive',type=lambda v:Path(v).resolve(),default=HERE)
    for k in ('build','trial','private'):
        p.add_argument('--'+k,type=lambda v:Path(v).resolve())
    args = p.parse_args()
    configure()
    if args.task == 'stage':
        stage(args)
    elif args.task == 'pins':
        sealed(args.work,args.archive)
    elif args.task == 'run':
        require(args.panel in PANELS,'need a panel')
        run(args.work,args.archive,args.panel)
    else:
        report(args.work, args.task=='report')


if __name__ == '__main__':
    main()
