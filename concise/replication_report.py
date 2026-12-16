"""Reconcile the independent replay, two Day 10 experiments and daily sensitivity table."""
from collections import defaultdict
import csv
import gzip
from math import sqrt
from pathlib import Path
from random import Random
import shutil
from tempfile import TemporaryDirectory

from balanced_inputs import DAYS
from balanced_report import counts, csv_bytes, estimates, events, interval, verify
from balanced_study import AFTER, PEER, REVISION, ROOT_DIR, day_protocol, protocol, pt, read
from check_layouts import AUDIT, audit_fixtures, check
from field_study import HOME, original

MANIFEST = '2ceba5c1e00b2d0bf0a4d8c802017d0b1f685043ab359bf2ffe5685b057a6a65'


def verify_replay():
    """Recover the three original streams in private scratch space for the unchanged verifier."""
    manifest = AUDIT/'SHA256SUMS'
    pt.require(pt.file_digest(manifest) == MANIFEST, 'changed replication manifest')
    with TemporaryDirectory() as tmp:
        for line in manifest.read_text().splitlines():
            digest, name = line.split('  ', 1)
            source = AUDIT/name
            path = source
            if name.startswith('replay/'):
                path = Path(tmp)/name
                path.parent.mkdir(parents=True, exist_ok=True)
                if name.endswith('/samples.ndjson'):
                    with gzip.open(str(source)+'.gz', 'rb') as stream, path.open('xb') as out:
                        shutil.copyfileobj(stream, out)
                else:
                    shutil.copyfile(source, path)
            pt.require(pt.file_digest(path) == digest, 'changed ' + name)
        verify(Path(tmp)/'replay', replay=True)


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def daily_summary():
    """An intersection requires the same window to clear every peer on both runs."""
    table = defaultdict(list)
    replay = defaultdict(list)
    for root in (ROOT_DIR, AUDIT/'replay'):
        for dataset in DAYS:
            for row in rows(root/f'daily/{dataset}.csv'):
                key = int(row['case']), dataset, row['window']
                table[key].append(row)
                if root != ROOT_DIR:
                    replay[key[0], key[2]].append(float(row['median_ratio']))
    summary = []
    for day in range(1, 13):
        cells = [table[day, name, w] for name in DAYS for w in pt.WINDOWS]

        def clears(fields, limit=1):
            return sum(max(float(r[f]) for r in cell for f in fields) < limit for cell in cells)

        launch, resident = (max(replay[day, w]) for w in pt.WINDOWS)
        summary.append(dict(day=day, both_primary=clears(['high']), both_64=clears(['group_64_high']),
                            both_order_strata=clears(['mech_first_paired', 'peer_first_paired']),
                            both_one_percent=clears(['high'], .99), both_five_percent=clears(['high'], .95),
                            replay_max_launch=launch, replay_max_resident=resident))
    return summary


def panel_plans(tag):
    """Recreate the auditor's two additional schedules using the actual frozen images."""
    base = read(ROOT_DIR, 'plan.json')
    plans = read(AUDIT, f'{tag}-plans.json')
    base['run_id'] = next(iter(plans.values()))['run_id']
    base['tools']['protocol.py'] = pt.digest(day_protocol())
    base['rounds'] = 32
    if tag == 'holdout':
        seed, passes, peer = 76121772, 4, PEER
        base.update(study='new', revision=REVISION)
        fixtures = audit_fixtures()[1]
        groups = {label: label.split('-')[0] for label in fixtures}
    elif tag == 'control':
        seed, passes, peer = 76121773, 2, '10-previous'
        prior = original(HOME/'original')
        base.update(study='control', previous_compiler=prior['compiler'], previous_checks=prior['checks'])
        base['cases'][peer] = dict(prior['cases'][AFTER], key=peer)
        frozen = read(ROOT_DIR, 'inputs.json')
        known = {**frozen['mazes'], **frozen['extra']}
        known.update({k: v[AFTER] for k, v in frozen['daily'].items()})
        groups = {r['case']: 'restart' for r in rows(ROOT_DIR/'capacity.csv') if int(r['prior_restarts'])}
        groups.update(dict.fromkeys(['pair0-first8', 'every-69121605', 'blind-a', 'blind-b',
                                     'wilson-523122017896603402', 'wilson-9318045225968458554'], 'no-restart'))
        fixtures = {k: known[k] for k in groups}
    else:
        raise ValueError(tag)
    labels, rng = sorted(fixtures), Random(seed)
    expected = {}
    for block in range(passes):
        rng.shuffle(labels)
        for label in labels:
            cases = {key: dict(base['cases'][key], **fixtures[label]) for key in (AFTER, peer)}
            name = f'{block:02}-{label}'
            expected[name] = dict(base, block=block, layout=label, cases=cases, seed=rng.getrandbits(63))
    pt.require(list(expected) == list(plans) and pt.seal(expected) == pt.seal(plans), 'changed ' + tag)
    return expected, groups, peer


def panel(tag):
    plans, groups, peer = panel_plans(tag)
    samples = defaultdict(lambda: ([], [], []))
    visits = []
    verify_samples = protocol()['verify_samples']
    with (AUDIT/f'{tag}.ndjson').open('rb') as stream:
        for name, plan in plans.items():
            n = (plan['rounds'] + plan['warmups']) * len(pt.WINDOWS) * len(plan['cases'])
            order = defaultdict(list)
            measured = verify_samples(plan, events(stream, n, order), pt.seal(plan))
            for w in pt.WINDOWS:
                first = [i == 0 for i in order[AFTER, w]]
                series = (measured[AFTER, w], measured[peer, w], first)
                label = plan['layout']
                for dest, values in zip(samples[label, w], series, strict=True):
                    dest.extend(values)
                visits.append(dict(visit=name, case=label, window=w, **estimates(*series)[0]))
        pt.require(not stream.read(1), 'extra event')
    results = []
    for (label, window), series in sorted(samples.items()):
        estimate, ratios = estimates(*series)
        row = dict(case=label, group=groups[label], window=window, **estimate)
        paired = [sqrt(x*y) for x, y in zip(ratios[::2], ratios[1::2], strict=True)]
        for prefix, values in [('', ratios), ('mirror_', paired)]:
            lo, mid, hi = interval(values, len(groups) * 2)
            row[prefix+'low'], row[prefix+'paired_ratio'], row[prefix+'high'] = lo, mid, hi
            row[prefix+'outcome'] = 'win' if hi < 1 else 'loss' if lo > 1 else 'open'
        results.append(row)
    for suffix, records in [('-passes', visits), ('', results)]:
        path = AUDIT/f'{tag}{suffix}.csv'
        pt.require(csv_bytes(records) == path.read_bytes(), 'different cells in ' + path.name)
    print(tag, 'wins, open, losses', counts(results), 'mirrored', counts(results, 'mirror_'))


if __name__ == '__main__':
    verify(ROOT_DIR)
    verify_replay()
    summary = daily_summary()
    pt.require(csv_bytes(summary) == (AUDIT/'day-summary.csv').read_bytes(), 'changed daily summary')
    print({k: sum(r[k] for r in summary) for k in summary[0] if k.startswith('both_')})
    check()
    panel('holdout')
    panel('control')
