"""Check the three development experiments separately from qualification."""
from argparse import ArgumentParser
from collections import defaultdict
from itertools import product
import csv
from random import Random
from statistics import median

from daily_panel import HERE, pt, read
from balanced_report import csv_bytes, events, interval
from balanced_study import ROOT_DIR
from focus_study import script

LINKS = '528c7e1393edfb1abf2d8724a75b47e538f87a226fc72cecdefb548a1afd1457'
PILOT = 'd5fb7358c0a52af3a56be4d1104167982d76ed5f7f47bf9e82b0e643100e41ca'


def summary(base, arm, family):
    ratios = [x/y for x, y in zip(arm, base, strict=True)]
    low, paired, high = interval(ratios, family)
    return dict(rounds=len(arm), base_ns=median(base), candidate_ns=median(arm),
                low=low, paired=paired, high=high,
                outcome='faster' if high < 1 else 'slower' if low > 1 else 'open')


def linker():
    sub = HERE/'linker'
    pt.require(pt.file_digest(sub/'variants.txt') == LINKS, 'different images')
    images = {}
    for line in (sub/'variants.txt').read_text().splitlines():
        key, arm, image, size = line.split()
        images[key, arm] = (image, int(size))
    days = [f'{d:02}-short' for d in (1, 2, 5, 8, 12)]
    arms = ['base', 'chains', 'front', 'both']
    return launch_series(sub, HERE/'ascii', days, arms, images)


def launch_series(sub, build, days, arms, images):
    meta = read(build/'builds.json')['cases']
    inputs = read(ROOT_DIR/'inputs.json')['daily']['original']
    pt.require(set(images) == set(product(days, arms)), 'arm list')
    for key in days:
        pt.require(images[key, 'base'][0] == meta[key]['exe'], 'baseline linkage')
    rng = Random(10490198)
    data = defaultdict(list)
    with (sub/'diagnostic.csv').open() as f:
        rows = csv.DictReader(f)
        for start in range(-4, 256, 2):
            rng.shuffle(days)
            for key in days:
                order = rng.sample(arms, len(arms))
                for j in range(2):
                    for i, arm in enumerate(order if not j else reversed(order)):
                        r = next(rows)
                        ns = int(r.pop('ns'))
                        pt.require(ns > 0 and r == dict(day=key, arm=arm, round=str(start+j), index=str(i),
                            input=inputs[key]['input'], answer=inputs[key]['stdout'], image=images[key,arm][0]),
                            'linker record')
                        if start >= 0:
                            data[key, arm].append(ns)
        pt.require(not next(rows, None), 'extra launch')
    return [dict(day=d, arm=k, bytes=images[d,k][1], **summary(data[d,'base'], data[d,k], len(days)*(len(arms)-1)))
            for d in sorted(days) for k in arms[1:]]


def startup():
    sub = HERE/'startup'
    meta = read(HERE/'builds.json')['cases']
    inputs = read(ROOT_DIR/'inputs.json')['daily']['original']
    images = {}
    hosts = {}
    for row in (sub/'variants.txt').read_text().splitlines():
        if row.startswith('image '):
            _, key, host, name, sha, size = row.split()
            pt.require((key,name) not in images, 'duplicate build')
            pt.require(hosts.setdefault(key,host) == host, 'changed class')
            images[key,name] = (sha,int(size))
    pt.require(set(hosts.values()) == {'line_small','stack','small'}, 'host coverage')
    days = sorted(hosts)
    digests = {meta[k]['prebuilt_host_sha256'] for k in days}
    pt.require(len(digests) == 3 and days == sorted(k for k,v in meta.items()
               if v['prebuilt_host_sha256'] in digests), 'incomplete group')
    rng = Random(5011721)
    intervals = defaultdict(list)
    with (sub/'main.csv').open() as f:
        rows = csv.DictReader(f)
        for i in range(-4,128):
            rng.shuffle(days)
            for key in days:
                r = next(rows)
                ns = int(r.pop('main_ns'))
                pt.require(ns > 0 and r == dict(day=key, round=str(i), image=images[key,'instrumented'][0],
                           input=inputs[key]['input'], answer=inputs[key]['stdout']), 'main diagnostic record')
                if i >= 0:
                    intervals[key].append(ns)
        pt.require(not next(rows, None), 'extra diagnostic observation')
    for k in days:
        if hosts[k] == 'line_small':
            pt.require(images[k,'base'] == images[k,'s'], 'different size control')
        del images[k,'instrumented']
    data = launch_series(sub, HERE, sorted(days), ['base','s','z','3'], images)
    for item in data:
        d = item['day']
        item.update(host=hosts[d], main_ns=median(intervals[d]), original_bytes=images[d,'base'][1])
    return data


def lookup():
    rows = []
    with (HERE/'lookup/traces.csv').open() as f:
        events = csv.DictReader(f)
        for kind, n in product(('text', 'dna', 'crlf'), (64, 128, 512, 4096, 32768, 1048576)):
            timings = defaultdict(list)
            for iteration in range(-2, 16):
                for vector in (iteration % 2 == 0, iteration % 2 != 0):
                    event = next(events)
                    ns = int(event.pop('ns'))
                    repeats = (524288+n-1)//n
                    pt.require(ns > 0 and event == dict(size=str(n), data=kind, round=str(iteration),
                               mode=str(vector).lower(), repeats=str(repeats)), 'lookup record')
                    if iteration >= 0:
                        timings[vector].append(ns/repeats)
            x, y = timings[False], timings[True]
            rows.append(dict(data=kind, size=n, rounds=len(x), scalar_ns=median(x), vector_ns=median(y),
                             paired=median(b/a for a,b in zip(x,y,strict=True))))
        pt.require(not next(events, None), 'extra lookup')
    return rows


def dispatch():
    folder = HERE/'dispatch'
    pt.require(pt.file_digest(folder/'pilot.json') == PILOT, 'pilot plans')
    verify = {}
    code = script(12)
    exec(code, verify)
    plans = read(folder/'pilot.json')
    fixtures = read(ROOT_DIR/'inputs.json')['daily']
    old = read(HERE/'ascii/builds.json')['cases']['12-short']
    pt.require(list(plans) == list(fixtures), 'pilot inventory')
    output = []
    with (folder/'samples.ndjson').open('rb') as f:
        for label, plan in plans.items():
            cases = plan['cases']
            pt.require(set(cases) == {'base','reuse','early','both'} and cases['base']['exe'] == old['exe']
                       and plan['tools']['protocol.py'] == pt.digest(code), 'dispatch variants')
            for case in cases.values():
                pt.require(case['build']['obj'] == old['obj'] and all(case[k] == v
                           for k,v in fixtures[label]['12-short'].items()), 'changed program or data')
            bins = verify['verify_samples'](plan, events(f, 132*4*2, defaultdict(list)), pt.seal(plan))
            for window, arm in product(pt.WINDOWS, ('early', 'reuse', 'both')):
                output.append(dict(dataset=label, window=window, arm=arm,
                                   **summary(bins['base',window], bins[arm,window], 24)))
        pt.require(not f.read(1), 'extra pilot records')
    return output


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    options = parser.parse_args()
    for function, n in [(lookup, 18), (linker, 15), (dispatch, 24), (startup, 24)]:
        path = HERE/function.__name__/'summary.csv'
        rows = function()
        pt.require(len(rows) == n, function.__name__)
        data = csv_bytes(rows)
        if options.save:
            with path.open('xb') as f:
                f.write(data)
        pt.require(data == path.read_bytes(), 'different '+path.name)
        print(function.__name__, n, 'summaries verified')
