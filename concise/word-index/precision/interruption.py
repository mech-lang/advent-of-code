"""Audit the interrupted study. Never generate an eight-panel decision here."""
from array import array
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import precision as trial
from precision import require, replay, pt, prior
import independent
import raw_check
from score import checked

COUNT = 324335
DIGEST = '6bf33d1609dc582e520535e8556a42a0b0ea5e6e1c39a7276edac85c7ab51bb6'
EXPECTED = [85,5,'resident',0,'p15']


def prefix(out, summary):
    plans = replay.schedule(out)
    observed = 0
    warm = 0
    full = 0
    size = 0
    h = hashlib.sha256()
    with (out/'preflight.ndjson').open('rb') as pre:
        for _, p in plans:
            if not p['block']:
                replay.check_preflight(pre,p,pt.seal(p))
        require(not pre.read(1), 'extra preflight')
    with gzip.open(out/'partial.ndjson.gz','rb') as raw:
        for visit, p in plans:
            plan = pt.seal(p)
            roster = p['cases']
            ids = {key:pt.seal(item) for key,item in roster.items()}
            for event in pt.schedule(p):
                line = raw.readline()
                if not line:
                    require(observed==COUNT and size==77201296 and h.hexdigest()==DIGEST,'wrong prefix')
                    require(full==18 and visit=='04-blind-b' and event==EXPECTED, 'wrong ending')
                    print('p08 preflight 272, retained',observed,'warmups',warm,'complete visits',full)
                    print('p08 first missing event',visit,event)
                    print('p08 exact bytes',size,'SHA-256',h.hexdigest())
                    summary.append(dict(panel='p08',records=observed,warmups=warm,
                                        unrecorded=565760-observed,win='',open='',loss='',
                                        status='interrupted'))
                    return
                h.update(line)
                size += len(line)
                row = json.loads(line)
                ns = row[2]
                slot = event[-1]
                require(type(ns) is int and ns>0, 'invalid time')
                expected = pt.record(plan,event,ids[slot],ns,roster[slot]['stdout'])
                require(line==pt.canonical(expected)+b'\n', 'wrong record or position')
                warm += event[0]<0
                observed += 1
            full += 1
    raise ValueError('expected partial evidence')


def audit(root, save=False):
    trial.configure()
    trial.panel_set(root)
    summary=[]
    for panel in trial.PANELS[:-1]:
        out = root/panel/'results'
        data, visits = replay.observations(out)
        for name, rows in prior.results(data,visits).items():
            require(replay.csv_bytes(rows)==(out/name).read_bytes(),'changed '+name)
        # Pair the records again in physical order and recalculate all rank limits.
        times = defaultdict(lambda:(array('Q'),array('Q')))
        n,w = independent.read_panel(out,times)
        ratios = {k: [x/y for x,y in zip(a,b,strict=True)] for k,(a,b) in times.items()}
        with (out/'by-order.csv').open() as f:
            raw_check.check_rows(csv.DictReader(f),ratios)
        results = checked(out)
        counts = Counter(r for _,r in results.values())
        below = sum(float(r['median'])<1 for r,_ in results.values())
        print(panel, 'preflight 272, medians below one',below,'of',len(results), flush=True)
        summary.append(dict(panel=panel,records=n,warmups=w,unrecorded=0,win=counts['win'],
                            open=counts['open'],loss=counts['loss'],status='complete'))
    prefix(root/'p08'/'results', summary)
    for name in ('by-order.csv','by-peer.csv','by-window.csv','timings.csv','panels.csv'):
        require(not (root/name).exists(), 'incomplete study cannot have a pooled score')
    require(not (root/'p08'/'results'/'samples.ndjson.gz').exists(), 'interrupted series marked complete')
    print('retained',sum(r['records'] for r in summary),'missing',sum(r['unrecorded'] for r in summary))
    print('no combined result')
    blob = replay.csv_bytes(summary)
    path = root/'observed.csv'
    if save:
        with path.open('xb') as f:
            f.write(blob)
    require(path.read_bytes()==blob, 'different summary')


if __name__=='__main__':
    audit(trial.HERE, '--save' in sys.argv)
