"""Admission of the frozen M1 replay only. This module never runs third-party code."""
import json
from pathlib import Path

from .protocol import (COMMAND, ENV, FORMATS, GENERAL, RETAINED, TUNED, digest,
                       file_digest, partition, render, require, summary, verify_samples)

PLAN = '842b56f8af0e4c9d60df26f9d804f4cf6e3c1fad41958aa5ea36fbe93bdbd7fe'
SAMPLES = 'e5889a45fff02c609217ddcbb8be1f9fe1b99ffa84b08ac443501fc5f499aec0'
COMPILER = 'c0f704f921c2bbe2382cd0564db5833ac366c2892a477da7a745ba21bab75b74'


def finalists(groups, windows):
    """Select by all three historical medians, before inspecting the replay."""
    from statistics import median
    timed = [s for records in groups.values() for s in records if s['timed']]
    result = {}
    for day in range(1, 13):
        daily = [s for s in timed if s['day'] == day]
        for key in (lambda s: s['measurement']['ms'],
                    lambda s: s['measurement']['time_times_fastest'],
                    lambda s: median(windows[s['key']]['resident']['ns'])):
            for r in sorted(daily, key=key)[:2]:
                result[r['key']] = r
    return result


def check_case(c, nomination, puzzle):
    m = nomination['measurement']
    key = nomination['key']
    require((c['key'], c['day'], c['lang'], c['id'], c['variant']) ==
            (key, nomination['day'], nomination['language'], m['id'], m['variant_index']),
            'wrong submission ' + key)
    require(c['env'] == ENV and c['command'] == COMMAND and c['backend'] == 'native',
            'wrong invocation ' + key)
    adapter = FORMATS.get((key, m['variant_index']), 'lines')
    require(c['adapter'] == adapter and c['input'] == puzzle['sha256']
            and c['stdout'] == digest(render(c['day'], puzzle['answers'], adapter)),
            'wrong fixture or adapter ' + key)
    if c['profile'] == GENERAL:
        build = c['build']
        require(c['lang'] == 'Mech' and build['profile'] == GENERAL
                and build['backend'] == 'cranelift' and build['compiler'] == COMPILER
                and build['exe'] == c['exe'] and build['source'] == c['source']
                and build['object_sha256'] == build['obj'] and build['imports'],
                'unapproved compiler, fallback or different object')
    else:
        require(c['profile'] == (TUNED if c['lang'] == 'Mech' else RETAINED)
                and c['build'] is None, 'unapproved control')


def replay(root, groups):
    folder = root / 'qualification'
    plan = json.loads((folder / 'plan.json').read_text())
    for name in ('collect.py', 'protocol.py', 'reader.c'):
        require(file_digest(folder / name) == plan['tools'][name], 'changed collector')
    stream = folder / 'replay.ndjson'
    require(file_digest(stream) == SAMPLES, 'unreviewed observation stream')
    with stream.open(encoding='ascii') as lines:
        samples = verify_samples(plan, map(json.loads, lines), PLAN)
    windows = json.loads((root / 'explorer/timings.json').read_text())
    chosen = finalists(groups, {v['key']: v for v in windows})
    expected = [(k, RETAINED) for k, v in chosen.items() if v['language'] != 'Mech']
    expected.extend((k, p) for k, v in chosen.items() if v['language'] == 'Mech' for p in (GENERAL, TUNED))
    fixtures = {}
    alternate = {}
    observed = []
    for c in plan['cases'].values():
        d = c['day']
        if d not in fixtures:
            path = root / f'day-{d:02d}' / ('expanded-timings.json' if d == 1 else 'measurements.json')
            data = json.loads(path.read_text())['inputs']
            fixtures[d] = data['puzzle']
            alternate[d] = data['example' if d == 1 else 'audit']
        check_case(c, chosen[c['key']], fixtures[d])
        observed.append((c['key'], c['profile']))
    partition(expected, observed, [], [], [])
    failed = challenges(folder, plan, fixtures, alternate)
    rows = summary(plan, samples)
    for row in rows:
        if row['key'] in failed:
            row['excluded'] = 'Failed original example · historical three-digit override'
    return dict(rounds=plan['rounds'], warmups=plan['warmups'], cpu=plan['cpu'],
                plan=PLAN, samples=SAMPLES, rows=rows,
                compiler=compiler_comparison(folder, plan))


def compiler_comparison(folder, main):
    trial = json.loads((folder / 'paired-stock.json').read_text())
    path = folder / 'ablation.ndjson'
    require(file_digest(path) == '6afe871262b5021769d49a84e04dfe6146b8c77ff0e69267a73f951aac0c8d60',
            'changed compiler comparison')
    with path.open(encoding='ascii') as lines:
        bins = verify_samples(trial, map(json.loads, lines),
                              '06c0094373243c2f1fdcaae0b3e1943930918e3f1d7146b8ebe15200d8849d26')
    restricted = {v['day']: v for v in main['cases'].values() if v['profile'] == GENERAL}
    controls = [v for v in trial['cases'].values() if v['profile'] == TUNED]
    partition(list(range(1, 13)), [v['day'] for v in controls], [], [], [])
    for name, c in trial['cases'].items():
        if c['profile'] == GENERAL:
            require(c == main['cases'][name], 'different restricted build')
            continue
        expected = restricted[c['day']]
        for key in ('key', 'variant', 'id', 'source', 'input', 'stdout', 'env', 'command'):
            require(c[key] == expected[key], 'different ' + key)
        for key in ('config', 'flags', 'provenance'):
            require(c['build'][key] == expected['build'][key], 'different ' + key)
    return dict(rounds=trial['rounds'], rows=summary(trial, bins))


def challenges(folder, plan, puzzles, alternate):
    pins = {
        'challenge.ndjson': 'd96361fd232f12567982f9a1bf2b7a254809993c9b15ba28bc5783bc1851fb04',
        'oracles.txt': '363eb83dd859a1c3a0090d95c17be44d079966ac9eac47d6fc665acde1d418e2',
        'rewrites.json': 'ebc94da44e977698e2b158541d51b445dd93bfdf65d2fed076c85ae10f99380c',
        'challenge.py': 'c3a07141359742c5699e5c3a6d3e6f55de67ad8fff61af391c8cde5f42bfbba9',
        'oracles.py': '3107b29acca4bab5c38335ad2035337fe831287281d4e465aed74181bda70925',
    }
    for name, pin in pins.items():
        require(file_digest(folder / name) == pin, 'changed challenge or evidence')
    checks = []
    for line in (folder / 'oracles.txt').read_text().splitlines():
        status, d, name, data, output = line.split()
        fixture = (puzzles if name == 'puzzle' else alternate)[int(d)]
        require(status == 'checked' and data == fixture['sha256'] and
                output == digest(render(int(d), fixture['answers'])), 'oracle mismatch')
        checks.append((int(d), name == 'puzzle'))
    partition([(d, mode) for d in puzzles for mode in (True, False)], checks, [], [], [])
    extra = json.loads((folder / 'rewrites.json').read_text())
    cases = plan['cases']
    images = cases | extra
    expected = [(name, 'alternate') for name in cases] + [(name, 'puzzle') for name in extra]
    expected += [(name, f'generated-{n}') for n in range(60) for name, c in images.items()
                 if c['profile'] == GENERAL and c['day'] in (1, 2, 3, 8)]
    passed, failed = [], []
    for line in (folder / 'challenge.ndjson').read_text().splitlines():
        row = json.loads(line)
        code, label = row['program'], row['case']
        c = images[code]
        require(row['binary'] == c['exe'], 'wrong challenge image')
        if label in ('alternate', 'puzzle'):
            f = (alternate if label == 'alternate' else puzzles)[c['day']]
            require(row['input'] == f['sha256'] and
                    row['expected'] == digest(render(c['day'], f['answers'], c.get('adapter', 'lines'))),
                    'wrong challenge oracle')
        valid = row['stdout'] == row['expected'] and row['status'] == 0 and row['stderr'] == digest(b'')
        require(row['passed'] is valid, 'incorrect challenge disposition')
        (passed if valid else failed).append((code, label))
    partition(expected, passed, failed, [], [])
    # Keep the actual failure in the evidence. New failures require review.
    require([(images[k]['key'], label) for k, label in failed] == [('01/ednl/c', 'alternate')],
            'unexpected list of failures')
    return {cases[k]['key'] for k, _ in failed}
