"""Verify counts, checksum agreement, and the matched control and index cost summaries."""
from collections import defaultdict
import csv
import json
from statistics import median
from panel import HERE, MECH, csv_bytes, shapes, pt, interval, verdict


REV = ('before', 'after')


def load(path):
    with (HERE/path).open() as f:
        return list(csv.DictReader(f))


def paired(path, expected, rounds, first):
    rows = defaultdict(lambda: defaultdict(dict))
    for row in load(path):
        label, r, v = row['case'], int(row['round']), row['version']
        pt.require(v in REV and r not in rows[label][v], 'duplicate or unexpected case')
        rows[label][v][r] = row
    pt.require(set(rows)==set(expected), path)
    for k, pair in rows.items():
        a,b = pair['before'],pair['after']
        pt.require(list(a)==list(b)==list(range(first,rounds)), 'missing round')
        yield k, a, b


def controls():
    panel = shapes()
    images = {v:json.loads((HERE/v/'builds.json').read_bytes())['cases'][MECH]['exe'] for v in REV}
    for name, a, b in paired('control.csv',panel,64,-4):
        for i in a:
            pt.require({a[i]['position'],b[i]['position']}=={'0','1'}, 'bad position')
            if i%2:
                pt.require(a[i]['position']!=a[i-1]['position'], 'order did not reverse')
            for r in [a[i],b[i]]:
                pt.require(r['exe']==images[r['version']] and r['input']==panel[name]['input'] and
                           r['answer']==panel[name]['stdout'] and min(int(r['launch_ns']),int(r['peak_bytes']))>0,
                           'bad control case')
        ratios = [int(b[i]['launch_ns'])/int(a[i]['launch_ns']) for i in range(64)]
        lo,mid,hi=interval(ratios,14)
        def midval(table,field):
            return median(int(table[i][field]) for i in range(64))
        yield dict(case=name,before_ns=midval(a,'launch_ns'),after_ns=midval(b,'launch_ns'),
                   paired=mid,low=lo,high=hi,outcome=verdict(lo,hi),before_rss=midval(a,'peak_bytes'),
                   after_rss=midval(b,'peak_bytes'))


def maps():
    keys = [f'axis{n}-gap{gap}' for n in [1,2] for gap in (1,2,4,8,16,32,63,64,65,128,4096)]
    keys.extend('00-'+label for label in shapes())
    for name,a,b in paired('map.csv',keys,20,-2):
        pt.require(len({r['checksum'] for t in [a,b] for r in t.values()})==1,'different results')
        for i in a:
            pt.require(int(a[i]['used_words'])>=int(b[i]['used_words']), 'space regression')
            pt.require(a[i]['keys']==b[i]['keys'] and a[i]['queries']==b[i]['queries'],'work mismatch')
        row = dict(case=name,keys=a[0]['keys'],queries=a[0]['queries'])
        for v, t in zip(REV,(a,b)):
            row[v+'_layout']=t[0]['layout']
            row[v+'_words']=t[0]['used_words']
            for field in ('build','query'):
                ns = [int(t[i][field+'_ns'])/int(t[i][field+'_repeats']) for i in range(20)]
                pt.require(min(ns)>0,'invalid duration')
                row[v+'_'+field+'_ns']=median(ns)
        yield row


def audit(write=False):
    extra = load('extra.csv')
    pt.require(len(extra)==len({x['input'] for x in extra})==24 and
               all(r['output']==r['before']==r['after'] for r in extra),'fresh checks')
    pt.require(load('release/extra.csv') == extra, 'different candidate replay')
    additional = load('release/additional-layouts.csv')
    pt.require(len(additional)==24 and len({x['input'] for x in extra+additional})==48 and
               all(r['output']==r['before']==r['after'] for r in additional), 'new candidate layouts')
    for name, fn in [('controls',controls),('maps',maps)]:
        data = csv_bytes(list(fn()))
        table = HERE/(name+'-summary.csv')
        if write:
            table.write_bytes(data)
        pt.require(table.read_bytes()==data, 'bad summary')
    print('48 distinct generated layouts and 24 repeats, 1904 launch/RSS records, 1584 map records')


if __name__=='__main__':
    audit()
