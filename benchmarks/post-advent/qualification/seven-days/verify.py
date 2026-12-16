"""Replay a pinned study using only Python 3, including the warmup rows."""
import csv
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
PLAY = HERE / 'replay'
REPEAT_PIN = '0581db817de896663cfe9da528e666e2f41aa012a5a4c7b3549803657760aafb'
PIN = '3c3355858c20b61737d826e3cf4839173ee3b7e56494ed8987f4859133456c07'
FILES = 'c9e8384aab5c7c073b76958a7c9314e2bfc430d18ee2a518bfc4a010f8739dcd'
DAYS = {1: 'retained.mec', 2: 'both.mec', 5: 'fast.mec', 6: 'graph.mec',
        7: 'part2.mec', 8: 'compact.mec', 10: 'fast.mec'}


def require(condition, name):
    if not condition:
        raise ValueError(name)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify():
    index = HERE / 'release.sha256'
    require(digest(index) == FILES, 'changed manifest')
    for line in index.read_text().splitlines():
        expected, path = line.split('  ', 1)
        require(digest(HERE / path) == expected, 'changed file ' + path)
    sys.path.insert(0, str(PLAY))
    import protocol as pt
    original = json.loads((PLAY / 'plan.json').read_bytes())
    repeat = json.loads((HERE / 'confirmation' / 'plan.json').read_bytes())
    require(original['cases'] == repeat['cases'], 'changed cases')
    require(original['seed'] != repeat['seed'], 'reused order')
    for name, pin in [('replay', PIN), ('confirmation', REPEAT_PIN)]:
        trial = HERE / name
        print(name)
        verify_trial(pt, trial, pin)


def verify_trial(pt, trial, pin):
    plan = json.loads((trial / 'plan.json').read_bytes())
    for name, value in plan['tools'].items():
        if name != 'meter.dylib':
            require(digest(trial / name) == value, 'collector file ' + name)
    require(pin == pt.seal(plan) == (trial / 'pin').read_text().strip(), 'plan')
    cases = plan['cases']
    relinks = {int(v['binary'].split('-')[0][1:]): v for v in records(HERE / 'relinks.ndjson')}
    require(set(relinks) == set(DAYS) and len(cases) == 20, 'field')
    oracles = json.loads((HERE / 'daily.json').read_bytes())
    require(set(map(int, oracles)) == set(DAYS), 'daily records')
    for code, case in cases.items():
        day = case['day']
        daily = oracles[str(day)]
        adapter = pt.FORMATS.get((case['key'],case['variant']), 'lines')
        require(case['adapter'] == adapter and case['input'] == daily['sha256'], code)
        require(case['stdout'] == pt.digest(pt.render(day, daily['answers'], adapter)), code)
        if code.startswith('s'):
            build, link = case['build'], relinks[day]
            require(build['profile'] == 'standard' and build['backend'] == 'cranelift', code)
            require(case['exe'] == build['exe'] == link['exe'], code + ' executable')
            require(link['program'] == build['obj'] == build['object_sha256'], code + ' object')
            require(link['host_sha256'] == build['prebuilt_host_sha256'], code + ' host')
            require(case['source'] == build['source'] ==
                    digest(HERE / 'programs' / f'day-{day:02}' / DAYS[day]), code + ' source')
            require(build['config'] == digest(HERE / 'programs' / f'day-{day:02}' / 'run.mcfg'), code + ' config')
    checks = records(HERE / 'answers.ndjson')
    require(len(checks) == 8 and Counter(v['day'] for v in checks) == Counter([1,*DAYS]), 'generated checks')
    for v in checks:
        require(v['count'] == 40 and v['exe'] == relinks[v['day']]['exe'], 'checked executable')
    checks = [json.loads(line) for line in (HERE / 'transfer.log').read_text().splitlines() if line.startswith('{')]
    counts = {r['name']:r['cases'] for r in checks if 'cases' in r}
    require(len(counts)==7 and set(counts.values())=={32}, 'transfer cases')
    network, = records(HERE / 'network.ndjson')
    net_exe = next(c['exe'] for c in checks if c['name']=='network')
    require(network['cases']==112 and network['exe']==net_exe, 'network checks')
    rows = records(trial / 'samples.ndjson')
    samples = pt.verify_samples(plan, rows, pin)
    require(len(rows) == (plan['rounds'] + plan['warmups']) * len(cases) * 2, 'warmups')
    require(len(samples) == 2*len(cases), 'samples')
    with (trial / 'results.csv').open() as f:
        table = list(csv.DictReader(f))
    require(Counter((row['code'],row['window']) for row in table) == Counter(samples.keys()), 'complete rows')
    family = 2 * (len(cases)-len(DAYS))
    for row in table:
        day, code, window = int(row['day']), row['code'], row['window']
        c = cases[code]
        require((day, row['key'], row['profile']) == (c['day'], c['key'], c['profile']), code)
        a, b = samples[f's{day:02}',window], samples[code,window]
        require(len(a) == len(b) == plan['rounds'], 'unpaired rounds')
        paired = [x/y for x,y in zip(a,b)]
        blocks = [math.sqrt(x*y) for x,y in zip(paired[::2],paired[1::2])]
        actual = [median(a), median(b), *pt.interval(blocks,family)]
        reported = [float(row[k]) for k in ('standard_ns','median_ns','low','standard_divided_by_other','high')]
        require(actual == reported, 'estimate ' + code)
    print(len(rows),'verified observations including warmups,', family, 'simultaneous comparisons')
    for day in DAYS:
        for w in pt.WINDOWS:
            peers = [r for r in table if r['code'][0]=='p' and int(r['day'])==day and r['window']==w]
            best = min(peers, key=lambda r:float(r['median_ns']))
            status = 'lead' if all(float(r['high']) < 1 for r in peers) else 'open'
            print(day,w,best['key'],*(round(float(best[k]),5) for k in ('standard_divided_by_other','low','high')),status)


def day_one():
    # This contrast changes source only. Retain the exact seven-day control,
    # executable and every peer image, even for the small follow-up.
    import importlib.util
    main = json.loads((PLAY / 'plan.json').read_bytes())
    original = dict(main['cases']['s01'],key='01/cmontella/previous')
    link = json.loads((HERE / 'slice-link.json').read_bytes())
    pair = [('slice01','52ea971a5ed82ac26ba4a6cc3db4a48d7e33dbb7b1630605a6768afa7e8d3416'),
            ('slice02','3c07ec565d1f362e273039fe8b2be9981973a63c117dcda46facba4e95e59771')]
    previous = None
    for name,pin in pair:
        trial = HERE / name
        spec = importlib.util.spec_from_file_location('day_one_protocol', trial / 'protocol.py')
        pt = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pt)
        plan = json.loads((trial / 'plan.json').read_bytes())
        require(pin == pt.seal(plan) == (trial / 'pin').read_text().strip(), 'day 1 plan')
        require(plan['rounds']==3200 and plan['warmups']==4, 'day 1 counts')
        for fname, value in plan['tools'].items():
            if fname != 'meter.dylib':
                require(digest(trial / fname) == value, 'day 1 collector ' + fname)
        cases=plan['cases']
        if previous is not None:
            require(cases==previous['cases'] and plan['seed']!=previous['seed'], 'day 1 pairs')
        previous=plan
        require(set(cases)=={'p01','p02','b01','s01'} and cases['b01']==original,'day 1 cases')
        for code in ('p01','p02'):
            require(cases[code]==main['cases'][code], 'day 1 peer')
        case=cases['s01']
        b=case['build']
        for key in ('input','stdout','adapter','backend','profile','command','env'):
            require(case[key]==original[key],'different '+key)
        for key in ('compiler','config','prebuilt_host_sha256','flags','profile','backend'):
            require(b[key]==original['build'][key],'different '+key)
        require(case['source']==b['source']==digest(HERE/'programs/day-01/fast.mec'),'day 1 source')
        require(case['exe']==b['exe']==link['exe'] and b['obj']==link['program'] and
                b['prebuilt_host_sha256']==link['host_sha256'],'day 1 link')
        a,b_check = records(HERE/'slice-answers.ndjson')
        for v in (a,b_check):
            require(v['count']==40 and v['exe']==case['exe'] and v['day']==1,'day 1 checks')
        samples=pt.verify_samples(plan,records(trial/'samples.ndjson'),pin)
        with (trial/'results.csv').open() as f:
            rows=list(csv.DictReader(f))
        require(Counter((r['code'],r['window']) for r in rows)==Counter(samples.keys()),'day 1 rows')
        for row in rows:
            code,w=row['code'],row['window']
            require((row['key'],row['profile'],row['day'])==(cases[code]['key'],cases[code]['profile'],'1'),'case key')
            a,b=samples['s01',w],samples[code,w]
            require(len(a)==len(b)==3200,'paired sample count')
            ratios=[x/y for x,y in zip(a,b)]
            blocks=[math.sqrt(x*y) for x,y in zip(ratios[::2],ratios[1::2])]
            computed=[median(a),median(b),*pt.interval(blocks,28)]
            require(computed==[float(row[k]) for k in ('standard_ns','median_ns','low','standard_divided_by_other','high')], 'day 1 interval')
            if code!='s01':
                print(name, code, w, *(round(x,6) for x in computed[2:]))


if __name__=='__main__':
    verify()
    day_one()
