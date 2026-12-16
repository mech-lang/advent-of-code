"""Verify the frozen replay, source identity, checks and paired estimates offline."""
import csv
import json
import math
from pathlib import Path
from statistics import median

from replay.protocol import WINDOWS, file_digest, interval, require, seal, verify_samples

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REPLAY = HERE / 'replay'
PIN = '21762d7d8ad4953242f27c355677977bfce4fc153c241fb1e21dc3bf94e33399'
DAYS = {3: ('both', 71), 4: ('compact', 116), 12: ('compact', 32)}


def read(path):
    return json.loads(path.read_text())


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def check_sources(plan):
    cases = plan['cases']
    peers = {k: v for k, v in read(HERE.parent / 'plan.json')['cases'].items()
             if v['day'] in DAYS and v['lang'] != 'Mech'}
    require(len(peers) == 6 and all(cases[k] == v for k, v in peers.items()), 'changed peers')
    require(set(cases) == set(peers) | {f'{p}{d:02}' for p in 'bsg' for d in DAYS}, 'wrong field')
    links = read(HERE / 'relinked.json')
    for day, (prior, checks) in DAYS.items():
        folder = ROOT / f'day-{day:02}'
        std = cases[f's{day:02}']
        prev = cases[f'b{day:02}']
        for field in ('compiler', 'prebuilt_host_sha256', 'config', 'profile'):
            require(std['build'][field] == prev['build'][field], f'changed {field} on Day {day}')
        paired_inputs = None
        for prefix in 'bsg':
            code = f'{prefix}{day:02}'
            case = cases[code]
            build = case['build']
            src = folder / ((prior if prefix == 'b' else 'fast') + '.mec')
            require(file_digest(src) == build['source'] == case['source'], f'source mismatch {code}')
            require(file_digest(folder / 'run.mcfg') == build['config'], f'policy mismatch {code}')
            require(case['backend'] == 'native' and build['backend'] == 'cranelift'
                    and build['exe'] == case['exe'] and build['profile'] == case['profile']
                    and case['input'] == std['input'] and case['stdout'] == std['stdout'],
                    f'wrong build or data {code}')
            if prefix == 'b':
                continue
            link = links[code]
            require(link['exe'] == case['exe'] and link['profile'] == case['profile']
                    and link['program'] == build['object_sha256'] == build['obj']
                    and link['host_sha256'] == build['prebuilt_host_sha256'], f'relink {code}')
            tests = records(HERE / f'{code}.ndjson')
            inputs = {t['case']: (t['input'], t['expected']) for t in tests}
            require(len(tests) == len(inputs) == checks and all(
                t['exe'] == case['exe'] and t['day'] == day and t['stdout'] == t['expected']
                for t in tests), f'probe failure {code}')
            require(paired_inputs is None or paired_inputs == inputs, 'different probe cohorts')
            paired_inputs = inputs


def compare(plan, times):
    field = plan['cases']
    family = len(WINDOWS) * (len(field) - len(DAYS))
    with (REPLAY / 'results.csv').open() as handle:
        rows = list(csv.DictReader(handle))
    expected = {(k, w) for k in field for w in WINDOWS}
    require(len(rows) == len(expected) and {(r['code'], r['window']) for r in rows} == expected,
            'wrong result set')
    for row in rows:
        code, window = row['code'], row['window']
        case = field[code]
        day = case['day']
        require((row['key'], row['profile'], int(row['day'])) ==
                (case['key'], case['profile'], day), 'wrong label')
        a = times[f's{day:02}', window]
        b = times[code, window]
        require(len(a) == len(b) == plan['rounds'], 'wrong repetition count')
        pairs = [x/y for x, y in zip(a, b)]
        blocks = [math.sqrt(x*y) for x, y in zip(pairs[::2], pairs[1::2])]
        low, estimate, high = interval(blocks, family)
        fields = ('standard_ns', 'median_ns', 'low', 'standard_divided_by_other', 'high')
        require(tuple(float(row[key]) for key in fields) == (median(a), median(b), low, estimate, high),
                f'estimates changed for {code} {window}')
        if code.startswith('p'):
            print(f"{case['key']:29} {window:8} {estimate:.4f} [{low:.4f}, {high:.4f}]")


def main():
    plan = read(REPLAY / 'plan.json')
    require(seal(plan) == PIN == (REPLAY / 'pin').read_text().strip(), 'changed plan')
    for name, folder in [('reader.c', HERE.parent), ('protocol.py', REPLAY),
                         ('collect.py', REPLAY), ('case.sb', REPLAY)]:
        require(file_digest(folder / name) == plan['tools'][name], f'changed collector {name}')
    check_sources(plan)
    rows = records(REPLAY / 'samples.ndjson')
    compare(plan, verify_samples(plan, rows, PIN))
    print(f'Verified {len(rows)} observations and {2*sum(n for _, n in DAYS.values())} checks.')


if __name__ == '__main__':
    main()
