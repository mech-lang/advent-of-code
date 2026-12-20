"""Describe panel-to-panel changes without selecting a subset for scoring."""
from collections import Counter
import csv
from pathlib import Path
import sys

from score import checked

ROOT = Path(__file__).resolve().parent
PANELS = [f'p{i:02d}' for i in range(1,9)]


def load(root):
    now = checked(root)
    old = checked(root.parent/'bounds')
    panels = [checked(root/p/'results') for p in PANELS]
    if any(other.keys() != now.keys() for other in [old,*panels]):
        raise ValueError('different sets of comparisons')
    return now, old, panels


def stability(root):
    now, old, panels = load(root)
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['day','dataset','peer','window','order','previous','fixed','median',
                  'panel_wins','panel_open','panel_losses','min_median','max_median',
                  'medians_below_one',*PANELS])
    for key in sorted(now,key=lambda k:(int(k[0]),*k[1:])):
        decisions = Counter(panel[key][1] for panel in panels)
        ratios = [float(panel[key][0]['median']) for panel in panels]
        out.writerow([*key,old[key][1],now[key][1],now[key][0]['median'],
                      *(decisions[k] for k in ('win','open','loss')),min(ratios),max(ratios),
                      sum(x<1 for x in ratios),*ratios])


def report(root):
    now,old,panels = load(root)
    print('# Advent results across eight panels\n')
    print('## Clear wins by day\n')
    print('| Day | Programs compared with Mech | Launch | Resident | Total | Earlier |')
    print('|---:|---:|---:|---:|---:|---:|')
    def rate(items):
        return f"{items.count('win')}/{len(items)}"
    for day in [*range(1,13),None]:
        subset = [k for k in now if not day or int(k[0]) == day]
        n = len({k[2] for k in subset})
        if len(subset)!=16*n:
            raise ValueError('missing comparison')
        cells = [str(day or 'All'),str(n)]
        for w in ('launch','resident'):
            cells.append(rate([now[k][1] for k in subset if k[3]==w]))
        cells.extend(rate([table[k][1] for k in subset]) for table in (now,old))
        print('| '+' | '.join(cells)+' |')
    print('\n## Any comparison without a clear win in either study\n')
    print('Median paired ratio and both upper bounds refer to the full new sample. '
          'The last two columns count individual panels with a favorable median and with a clear win. '
          'A panel uses one eighth of the data. Rounding can hide a small difference from 1.\n')
    print('| Input | Peer | Window | First | Earlier | Current | Ratio | Upper | Group upper | Median < 1 | Clear |')
    print('|---|---|---|---|---|---|---:|---:|---:|---:|---:|')
    for k in sorted(now,key=lambda k:(int(k[0]),*k[1:])):
        if now[k][1] == old[k][1] == 'win':
            continue
        r,v = now[k]
        s = [k[1], k[2], k[3], 'Mech' if k[4]=='mech_first' else 'Peer',old[k][1],v]
        s += [f'{float(r[f]):.7f}' for f in ('median','high','group_high')]
        s += [f"{sum(float(p[k][0]['median'])<1 for p in panels)}/8",
              rate([p[k][1] for p in panels])]
        print('| '+' | '.join(s)+' |')
    print('\n## Absolute times on the original puzzle inputs\n')
    print('Both orders combined for description only. Each row compares paired observations with the '
          'indicated submission. Times are marginal medians. Ratios are medians of paired Mech time '
          'divided by peer time. The [separate orders](TIMINGS.md) determine the score.\n')
    print('| Day | Peer | Mech launch ms | Peer ms | Ratio | Mech resident µs | Peer µs | Ratio |')
    print('|---:|---|---:|---:|---:|---:|---:|---:|')
    with (root/'by-peer.csv').open() as f:
        entries = [r for r in csv.DictReader(f) if r['dataset']=='original']
    cart = {(int(r['day']), r['peer'],r['window']):r for r in entries}
    ids = sorted({(d,p) for d,p,w in cart})
    if len(ids)!=22 or len(cart)!=44 or len(entries)!=44:
        raise ValueError('missing original pair')
    for d,p in ids:
        parts = [str(d), p]
        for w,scale,places in [('launch',1e6,5),('resident',1e3,3)]:
            r = cart[d,p,w]
            parts += [f"{float(r[k+'_ns'])/scale:.{places}f}" for k in ('mech','peer')]
            parts.append(f"{float(r['paired_ratio']):.6f}×")
        print('| '+' | '.join(parts)+' |')


if __name__=='__main__':
    if '--summary' in sys.argv:
        report(ROOT)
    else:
        stability(ROOT)
