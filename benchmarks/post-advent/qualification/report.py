"""Re-create the two CSVs and the per-day score table from the locked samples."""
import csv
import json
from pathlib import Path
from statistics import median
from .admit import replay
from .historical import check_inventory, frozen_join
from .protocol import GENERAL, RETAINED, TUNED, WINDOWS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def score(rows, window):
    main, = [r for r in rows if r['profile'] == GENERAL]
    peers = [r for r in rows if r['profile'] == RETAINED and not r.get('excluded')]
    other = min(peers, key=lambda r: r[window]['ns'])
    times = main[window]['ns'], other[window]['ns']
    intervals = [v[window]['paired'] for v in peers]
    verdict = ('faster' if all(hi < 1 for _, _, hi in intervals) else
               'slower' if any(lo > 1 for lo, _, _ in intervals) else 'inconclusive')
    return dict(mech_ns=times[0], peer=other['key'], peer_ns=times[1],
                times_fastest=times[0] / min(times), times_peer=times[0] / times[1],
                decision=verdict)


def save(name, rows):
    with (HERE / name).open('w', newline='') as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    groups = json.loads((ROOT / 'cumulative/submissions.json').read_text())
    timed = {e['key']: e['measurement'] for group in groups.values() for e in group if e['timed']}
    check_inventory(ROOT, timed)
    for record in json.loads((ROOT / 'explorer/timings.json').read_text()):
        frozen_join(record, timed.pop(record['key']))
    if timed:
        raise ValueError('incomplete historical coverage')
    results = replay(ROOT, groups)
    scores = []
    comparisons = []
    for panel, labels in [(results, 'finalists'), (results['compiler'], 'compiler')]:
        for day in range(1, 13):
            rows = [r for r in panel['rows'] if int(r['key'][:2]) == day]
            mech, = [r for r in rows if r['profile'] == GENERAL]
            for w in WINDOWS:
                if labels == 'finalists':
                    scores.append(dict(day=day, window=w, **score(rows, w)))
                for r in rows:
                    if r is mech:
                        continue
                    low, mid, high = r[w]['paired']
                    profile = 'peer' if r['profile'] != TUNED else (
                        'standard' if labels == 'compiler' else 'historical-control')
                    comparisons.append(dict(study=labels, day=day, window=w, rounds=panel['rounds'],
                                            participant=r['key'], profile=profile, excluded=r.get('excluded', ''),
                                            restricted_ns=mech[w]['ns'], comparison_ns=r[w]['ns'],
                                            paired_median=mid, low=low, high=high,
                                            restricted_sha256=mech['executable'], comparison_sha256=r['executable']))
    save('scores.csv', scores)
    save('comparisons.csv', comparisons)
    for w in WINDOWS:
        rows = [r for r in scores if r['window'] == w]
        print(w, 'median', median(r['times_fastest'] for r in rows))
        for group in ('faster', 'inconclusive', 'slower'):
            print(group, [r['day'] for r in rows if r['decision'] == group])


if __name__ == '__main__':
    main()
