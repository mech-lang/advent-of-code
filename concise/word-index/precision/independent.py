"""Recompute every split using physical event order, separately from report()."""
from array import array
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
from statistics import median
import sys

import precision as trial
from raw_check import bounds, check, digest, indices, verdict


def read_panel(root, rows):
    plans = trial.replay.schedule(root)
    pins = json.loads((root/'schedule.json').read_bytes())
    count = skipped = 0
    with gzip.open(root/'samples.ndjson.gz','rb') as f:
        for visit, plan in plans:
            check(pins[visit] == digest(plan), 'visit hash')
            roster = plan['cases']
            check((len(roster),plan['warmups'],plan['rounds']) == (34,4,256), 'protocol')
            ids = {k:digest(v) for k,v in roster.items()}
            for rnd in range(-4,256):
                used = set()
                cells = defaultdict(list)
                for j in range(68):
                    event, identity, ns, answer, seal = json.loads(next(f))
                    i,d,w,pos,key = event
                    case = roster[key]
                    bucket = cells[d,w]
                    check(i==rnd and d==case['day'] and w in ('launch','resident')
                          and (key,w) not in used and pos==len(bucket), 'wrong event')
                    check(type(ns) is int and ns>0 and ids[key]==identity and answer==case['stdout'],
                          'bad sample')
                    check(seal==digest([pins[visit],[event,identity,ns,answer]]),'bad hash')
                    bucket.append((j, key, ns))
                    used.add((key,w))
                    count += 1
                if rnd < 0:
                    skipped += len(used)
                    continue
                for (d,w), bucket in cells.items():
                    (mp,mk,ms), = [x for x in bucket if roster[x[1]]['lang']=='Mech']
                    for pos,key,ns in bucket:
                        if key==mk:
                            continue
                        side = 'mech_first' if mp<pos else 'peer_first'
                        pair = plan['dataset'],d,w,roster[key]['key'],side
                        a,b = rows[pair]
                        a.append(ms)
                        b.append(ns)
        check(f.read()==b'' and (count,skipped)==(565760,8704),'extra or incomplete')
    return count, skipped


def verify(root):
    trial.configure()
    trial.panel_set(root)
    data = defaultdict(lambda:(array('Q'),array('Q')))
    events = warm = 0
    for i in range(1,9):
        n, m = read_panel(root/f'p{i:02d}'/'results',data)
        events += n
        warm += m
    check((events,warm,len(data))==(4526080,69632,352),'inventory')
    print(events,'processes,',warm,'warmups,',events-warm,'scored')
    ranks = {n:tuple(k+1 for k in indices(n)) for n in (8192,256)}
    check(ranks=={8192:(3924,4269),256:(98,159)},'rank check')
    print('one-based ranks',ranks)
    result = Counter()
    with (root/'timings.csv').open() as f:
        for r in csv.DictReader(f):
            cell = r['input'], int(r['day']), r['window'], r['peer'], r['first']
            check(cell in data,'unknown or duplicate')
            a,b = data.pop(cell)
            check(len(a)==len(b)==8192,'incomplete series')
            check(median(a)/1000==float(r['mech_us']) and median(b)/1000==float(r['peer_us']),
                  'incorrect absolute time')
            values = [x/y for x,y in zip(a,b,strict=True)]
            first = bounds(values)
            other = bounds([median(values[i:i+32]) for i in range(0,8192,32)])
            for prefix, vals in (('',first),('group_',other)):
                check(vals==tuple(float(r[prefix+k]) for k in ('low','ratio','high')), 'bound or ratio')
            status = verdict(first,other)
            check(status==r['decision'],'decision')
            result[r['window'],status]+=1
    check(not data and result.total()==352,'missing decision')
    print(sorted(result.items()))


if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else trial.HERE)
