"""Recompute focused results from sealed visits, checking exact outputs and all event positions."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from math import sqrt
from pathlib import Path
from statistics import median

from balanced_report import counts, csv_bytes, estimates, events, interval
from focus_study import FROZEN, PANELS, fixtures, pt, script, validated, visits

JOINT = 220
ARCHIVE = 'd88fae81c251e74a641a8a1c2536d314c7003dc9dca96deecdc1463677e12d2f'


def scores(study, series):
    day, _, _, passes, rounds, family = PANELS[study]
    result, values = estimates(*series)
    pt.require(len(values) == passes * rounds, 'wrong number of pairs')
    mirrored = [sqrt(a*b) for a, b in zip(values[::2], values[1::2], strict=True)]
    checks = [('', values, family), ('mirror_', mirrored, family), ('joint_', values, JOINT)]
    if day == 8:
        groups = [median(values[i:i+64]) for i in range(0, len(values), 64)]
        checks.append(('group_64_', groups, family))
    for prefix, ratios, divisor in checks:
        lo, mid, hi = interval(ratios, divisor)
        result[prefix+'low'], result[prefix+'paired_ratio'], result[prefix+'high'] = lo, mid, hi
        result[prefix+'outcome'] = 'win' if hi < 1 else 'loss' if lo > 1 else 'open'
    return result


def panel(root, study, state):
    day, peer, *_ = PANELS[study]
    key = f'{day:02}-short'
    namespace = {}
    exec(script(day), namespace)
    path = root/study
    samples = defaultdict(lambda: ([], [], []))
    passes = []
    with (path/'samples.ndjson').open('rb') as stream, (path/'preflight.ndjson').open('rb') as checks:
        for name, plan in visits(study, state):
            pin = pt.seal(plan)
            if not plan['block']:
                for k, case in sorted(plan['cases'].items()):
                    for window in pt.WINDOWS:
                        expected = dict(key=k, window=window, case=pt.seal(case), plan=pin,
                                        output=case['stdout'], ok=True)
                        pt.require(pt.seal(json.loads(next(checks))) == pt.seal(expected), 'wrong preflight')
            n = (plan['warmups'] + plan['rounds']) * len(pt.WINDOWS) * len(plan['cases'])
            order = defaultdict(list)
            measured = namespace['verify_samples'](plan, events(stream, n, order), pin)
            for window in pt.WINDOWS:
                label = plan['layout']
                order_by_round = [i == 0 for i in order[key, window]]
                series = (measured[key, window], measured[peer, window], order_by_round)
                for dest, vals in zip(samples[label, window], series, strict=True):
                    dest.extend(vals)
                passes.append(dict(visit=name, case=label, window=window, **estimates(*series)[0]))
        pt.require(not stream.read(1) and not checks.read(1), 'surplus event or check')
    results = [dict(case=label, window=window, **scores(study, seq))
               for (label, window), seq in sorted(samples.items())]
    pt.require(len(results) == len(fixtures()[study])*2, 'missing case')
    return results, passes


def interrupted(root):
    # ENOSPC stopped the first attempt partway through a visit. Keep its
    # complete prefix for inspection but never send partial trials to scores().
    path = root/'interrupted-holdout.ndjson'
    pt.require(pt.file_digest(path) == '85a1f904487e8f2d3bfd364aa3ea5ab006fb0244415a26e799648b39a1de070f',
               'changed interruption log')
    namespace = {}
    exec(script(10), namespace)
    seen = 0
    with path.open('rb') as stream:
        for name, plan in visits('holdout', validated(root)):
            pin = pt.seal(plan)
            for event in namespace['schedule'](plan):
                line = stream.readline()
                if not line:
                    pt.require(seen == 12492 and name == '03-wilson-2301190837337223657',
                               'missing interruption records')
                    return
                row = json.loads(line)
                case = plan['cases'][event[-1]]
                ns = row[2]
                pt.require(type(ns) is int and ns > 0 and
                           pt.canonical(pt.record(pin, event, pt.seal(case), ns, case['stdout'])) + b'\n' == line,
                           'unbound partial observation')
                seen += 1
    raise ValueError('expected an incomplete trial')


def archive(root):
    files = ['builds.json', 'checks.txt', 'run_id']
    for study in PANELS:
        files.extend(f'{study}/{file}' for file in ('preflight.ndjson', 'samples.ndjson'))
    return pt.seal({name: pt.file_digest(root/name) for name in files})


def analyze(root, save=False):
    state = validated(root)
    total = 0
    for study in PANELS:
        results, passes = panel(root, study, state)
        print(study, 'wins / open / losses', counts(results), 'mirror', counts(results, 'mirror_'),
              'joint', counts(results, 'joint_'), '64-round', counts(results, 'group_64_') if PANELS[study][0]==8 else '-')
        total += len(results)
        for name, rows in [('comparisons', results), ('passes', passes)]:
            target = root/study/(name+'.csv')
            payload = csv_bytes(rows)
            if save:
                target.write_bytes(payload)
            else:
                pt.require(target.read_bytes() == payload, 'stale results ' + study)
    pt.require(total == JOINT, 'wrong comparison family')
    print('Verified', total, 'comparisons. Archive', archive(root))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, help='fresh private run of the pinned experiments')
    args = parser.parse_args()
    if not args.replay:
        pt.require(archive(FROZEN) == ARCHIVE, 'different archive')
        interrupted(FROZEN)
        from focus_profile import profile_rows
        pt.require(csv_bytes(profile_rows(FROZEN)) == (FROZEN/'profile-summary.csv').read_bytes(),
                   'wrong profile summary')
    analyze(args.replay or FROZEN, save=bool(args.replay))
