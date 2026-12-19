"""Check host-only experiments and reconstruct all comparisons. Run with assertions enabled."""
import csv
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from random import Random
from statistics import median

import trace_run
from balanced_report import interval
from paired import checks, compare, inputs, inventory, read, require

HERE = Path(__file__).resolve().parent
KEY = '02-short'
SCREENS = {
    'exits': ([1,2,8], ['base','call','libc','quick']),
    'sizes': ([1,2,3,4,11], ['base','bare','prefix','bare-prefix']),
    'stream-select': ([2], ['base','stream']),
}


def screen(name, group, base):
    fixtures = inputs()['original']
    ds, arms = SCREENS[name]
    days = [f'{day:02}-short' for day in ds]
    require(group.keys()==set(arms) and all(row.keys()==set(days) for row in group.values()), 'arm list')
    for key in days:
        require(group['base'][key]['exe']==base[key]['exe'], 'unmatched baseline')
        if name!='exits':
            require(group['base'][key]['host']==base[key]['prebuilt_host_sha256']
                    and all(group[a][key]['obj']==base[key]['obj'] for a in arms), 'wrong host or application')
    def schedule():
        rng = Random(10490198)
        for r in range(-4,256,2):
            rng.shuffle(days)
            for key in days:
                order = rng.sample(arms,len(arms))
                for j in (0,1):
                    for i,arm in enumerate(order[::1-2*j]):
                        yield key, arm, r+j, i
    ns = {}
    with (HERE/(name+'.csv')).open() as f:
        for row, wanted in zip(csv.DictReader(f), schedule(), strict=True):
            k, arm, n, i = wanted
            require((row['day'],row['arm'],int(row['round']),int(row['index']))==wanted and
                    row['image']==group[arm][k]['exe'] and row['input']==fixtures[k]['input'] and
                    row['answer']==fixtures[k]['stdout'] and int(row['ns'])>0, 'bad launch')
            ns[k,arm,n] = int(row['ns'])
    for key in sorted(days):
        a = [ns[key,'base',i] for i in range(256)]
        for arm in arms[1:]:
            b = [ns[key,arm,i] for i in range(256)]
            pairs = list(zip(a,b,strict=True))
            yield (name,key,'launch',arm,median(a)/1000,median(b)/1000,
                   median(y-x for x,y in pairs)/1000,
                   *interval([y/x for x,y in pairs],len(days)*(len(arms)-1)))


def verify():
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    previous = HERE.parent/'reader'
    base, current = inventory(previous), inventory(HERE)
    checks(HERE,current)
    for key,b in current.items():
        a = base[key]
        if key==KEY:
            require(dict(a,exe=b['exe'],prebuilt_host_sha256=b['prebuilt_host_sha256'])==b
                    and a['exe']!=b['exe'], 'expected just a link change')
        else:
            require(a==b, 'changed uninvolved build')
    for folder,kind in [(base,'small'),(current,'stream')]:
        require((HERE/(kind+'-entry.txt')).read_text().splitlines()[0]==folder[KEY]['prebuilt_host_sha256'],
                'stack evidence')
    rows = [json.loads(r) for r in (HERE/'controls.ndjson').read_text().splitlines()]
    original = [json.loads(r) for r in (previous/'signal/checks.ndjson').read_text().splitlines()]
    require(len(rows)==4,'missing control')
    for name in ('peaks','literal'):
        a,b = [next(r for r in rows if r['command']==name+'-'+tag) for tag in ('borrow','stream')]
        require(a in original and a['host']==base[KEY]['prebuilt_host_sha256']
                and dict(a,host=current[KEY]['prebuilt_host_sha256'],command=b['command'],exe=b['exe'])==b,
                'wrong transfer controls')
    out = io.StringIO()
    with redirect_stdout(out):
        trace_run.report(HERE/'raw.csv',previous/'builds.json')
    require(out.getvalue()==(HERE/'summary.csv').read_text(), 'trace changed')
    traces = read(HERE/'traces.json')
    require(set(traces)==set(trace_run.KEYS),'trace count')
    for key, record in traces.items():
        b = base[key]
        require((record['solver'],record['app/program.o'],record['host.o'])==
                (b['exe'],b['obj'],b['prebuilt_host_sha256']), 'unmatched probe')
    for r in csv.DictReader((HERE/'raw.csv').read_text().splitlines()):
        require(traces[r['key']]['trace']==r['image'],'probe substitution')
    screens = read(HERE/'screens.json')
    report = csv.writer(sys.stdout,lineterminator='\n')
    report.writerow('study,case,window,arm,base_us,candidate_us,paired_delta_us,lower,ratio,upper'.split(','))
    for name in SCREENS:
        report.writerows(screen(name,screens[name],base))
    cases = {'base':base[KEY]}
    for arm, batch in [('bare','sizes'),('stream','stream-select')]:
        pins = screens[batch][arm][KEY]
        cases[arm] = dict(base[KEY], exe=pins['exe'], prebuilt_host_sha256=pins['host'])
    report.writerows(compare(HERE/'trial',2,cases))
    require(cases['stream']['exe']==current[KEY]['exe'], 'unexpected relink difference')
    report.writerows(compare(HERE/'release',2,{'base':base[KEY],'stream':current[KEY]}))


if __name__=='__main__':
    verify()
