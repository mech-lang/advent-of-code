"""Render all 32 comparisons. No scores are computed from rounded columns."""
from pathlib import Path
from collections import Counter
import csv
import sys

LABELS={'original':'Original','changed':'Changed','blind-a':'A','blind-b':'B'}
COMP=['before/C','after/C','after/before','C-repeat']
ROWS=[(str(d),lbl,mode,order) for d in [1,8] for lbl in LABELS for mode in ['launch','resident']
      for order in ['Mech first','C first']]
def detail(r):
    end=max(float(r['upper']),float(r['grouped_upper']))
    return f"{float(r['ratio']):.5f}× ({r['decision']}, {end:.5f})"

def report(root):
    result={}
    with (root/'results.csv').open() as f:
        for r in csv.DictReader(f):
            key=tuple(r[name] for name in ['day','dataset','window','order','comparison'])
            if key in result:raise ValueError('duplicate')
            result[key]=r
    if set(result)!={(*k,c) for k in ROWS for c in COMP}:raise ValueError('incomplete')
    print('# Paired timings on Apple M1\n')
    print('The ratio is the median of the paired ratios. Each cell uses 1,024 pairs. '
          'An open result includes parity in at least one of the two tests or fails to agree on direction. '
          'A and B are familiar inputs. Every displayed time is in microseconds.\n')
    print('| Day | Window | Order | Before vs C | After vs C | After vs before | C repeat vs C |')
    print('|---|---|---|---:|---:|---:|---:|')
    printcounts=lambda s:' / '.join(str(s[k]) for k in ('faster','open','slower'))
    for d in ('1','8'):
        for m in ('launch','resident'):
            for o in ('Mech first','C first'):
                totals=[printcounts(Counter(result[d,l,m,o,c]['decision'] for l in LABELS)) for c in COMP]
                print(f'| {d} | {m} | {o} | '+' | '.join(totals)+' |')
    print('\nCounts in each cell read faster / open / slower. The C repeat compares the two executions of the same executable. '
          'Each C measurement is paired with its own Mech launch. The last value in each ratio cell below is the larger upper bound. '
          'See [results.csv](results.csv) for both intervals and unrounded ratios.')
    for m in ['launch','resident']:
        print('\n## '+m.capitalize()+'\n')
        print('| Day | Input | First | Before µs | C µs | Before / C | After µs | C µs | After / C | After − before µs¹ | After / before |')
        print('|---|---|---|---:|---:|---|---:|---:|---|---:|---|')
        for d,l,mode,o in ROWS:
            if mode!=m:continue
            before,after,delta=[result[d,l,m,o,c] for c in COMP[:3]]
            values=[d,LABELS[l],o.split()[0]]
            for row in [before,after]:
                values.extend([f"{float(row['x_us']):.3f}",f"{float(row['y_us']):.3f}",detail(row)])
            values.extend([f"{float(delta['delta_us']):+.3f}",detail(delta)])
            print('| '+' | '.join(values)+' |')
        print('\n¹ Median of the differences within the same round. It can differ from subtracting the two medians.')

if __name__=='__main__':
    report(Path(sys.argv[1]))
