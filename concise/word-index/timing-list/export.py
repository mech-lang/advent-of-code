"""Export each complete table separately. No inference across experiments or panels."""
from collections import Counter
from contextlib import redirect_stdout
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'bounds'
NEW = HERE.parent/'precision'
sys.path.insert(0,str(BASE))
from timings import show


def check(ok,why):
    if not ok:
        raise ValueError(why)


def pinned(root, path):
    lines = (root/'SHA256SUMS').read_text().splitlines()
    want = sha256(path.read_bytes()).hexdigest()+'  '+str(path.relative_to(root))
    check(lines.count(want)==1, 'missing or changed source '+str(path))


def sheet(folder, markdown):
    buf=StringIO()
    with redirect_stdout(buf):
        show(folder, markdown)
    return buf.getvalue()


def original():
    with (BASE/'by-peer.csv').open() as f:
        source=[r for r in csv.DictReader(f) if r['dataset']=='original']
    pairs={(int(r['day']),r['peer'],r['window']):r for r in source}
    keys=sorted(set((d,p) for d,p,w in pairs))
    check(len(source)==len(pairs)==44 and len(keys)==22,'original inputs')
    print('## Original puzzle inputs in the last complete study\n')
    print('Launch covers process start through exit in milliseconds. Resident covers the remaining '
          'stdin after one readiness byte through receipt of the answer in microseconds. Both orders '
          'are combined here for description only. Ratios are medians of paired Mech time divided by peer time. '
          'The two time columns are separate medians, so dividing them may give a different number.\n')
    print('| Day | Submission | Mech launch ms | Peer ms | Ratio | Mech resident µs | Peer µs | Ratio |')
    print('|---:|---|---:|---:|---:|---:|---:|---:|')
    for d,p in keys:
        day,author,lang=p.split('/')
        check(int(day)==d,'wrong day')
        cols=[str(d),author+' · '+lang.capitalize()]
        for w,scale,n in [('launch',1e6,4),('resident',1e3,3)]:
            r=pairs[d,p,w]
            cols.extend(f"{float(r[k+'_ns'])/scale:.{n}f}" for k in ('mech','peer'))
            cols.append(f"{float(r['paired_ratio']):.4f}×")
        print('| '+' | '.join(cols)+' |')


def produce():
    pinned(NEW, NEW/'observed.csv')
    with (NEW/'observed.csv').open() as f:
        audit=list(csv.DictReader(f))
    check([r['panel'] for r in audit]==[f'p{i:02d}' for i in range(1,9)],'panels')
    check([r['status'] for r in audit]==['complete']*7+['interrupted'],'unexpected completion')
    outcomes=[]
    all_csv=StringIO()
    write=csv.writer(all_csv,lineterminator='\n')
    master=None
    for tag in ['bounds',*(r['panel'] for r in audit[:-1])]:
        official=tag=='bounds'
        source=BASE if official else NEW/tag/'results'
        for f in ('by-order.csv','by-peer.csv'):
            pinned(BASE if official else NEW,source/f)
        data=sheet(source,False)
        columns,*rows=csv.reader(StringIO(data))
        keys=[tuple(r[:5]) for r in rows]
        check(len(set(keys))==len(keys)==352,'incomplete rows')
        if official:
            check((source/'timings.csv').read_text()==data,'incorrect reference')
            master=keys
            write.writerow(['study','panel','pairs',*columns])
        check(master==keys,'changed comparison set')
        counts=Counter(r[-1] for r in rows)
        if not official:
            expected=next(e for e in audit if e['panel']==tag)
            check(all(counts[k]==int(expected[k]) for k in ('win','open','loss')),'panel decisions')
            title=f"**{tag} only.** One complete panel of the [interrupted replication](../precision/README.md). "
            title+="The experiment has no combined score. [All timing lists](README.md)"
            yield tag+'.md', sheet(source,True).replace('\n\n', '\n\n'+title+'\n\n',1)
        outcomes.append((tag,counts))
        for r in rows:
            write.writerow(['bounds' if official else 'precision', '' if official else tag, 1024,*r])
    yield 'timings.csv',all_csv.getvalue()
    out=StringIO()
    with redirect_stdout(out):
        print('# Advent 2026 timings on Apple M1\n')
        print('**[Last complete study, all 352 comparisons](../bounds/TIMINGS.md)** · '
              '[All separate tables in one CSV](timings.csv) · [Raw records and verification](../bounds/README.md)\n')
        print('The earlier complete study scored **345 clear wins, seven inconclusive comparisons and zero clear losses** '
              'across 22 specific peer programs, four familiar inputs, two timing windows and both orders. '
              'This covers the retained builds on one machine. The Day 1 C program by ednl passed the timed inputs '
              'but failed an earlier example.\n')
        original()
        print('\n## Later individual panels\n')
        print('The [follow-up](../precision/README.md) stopped during panel 8. There is no combined score. '
              'Every link below shows the absolute medians, ratios and both upper bounds for one complete panel. '
              'The CSV has 2,816 individually labeled rows, including the earlier complete study. Both absolute time '
              'columns in that file use microseconds. Keep the study, panel, day, peer, input, order and window in '
              'the key. Never select the best panel for each comparison.\n')
        print('| Timing table | Clear wins | Inconclusive | Clear losses |')
        print('|---|---:|---:|---:|')
        for tag,c in outcomes[1:]:
            print(f"| [{tag}]({tag}.md) | {c['win']} | {c['open']} | {c['loss']} |")
        print('\n[Panel 8 partial evidence](../precision/p08/results/partial.ndjson.gz) · '
              '[Interruption details](../precision/interruption.txt) · [Storage fix and tests](../reserve-log/README.md)\n')
        print('Verify this export from the repository root with `python3 -B concise/word-index/timing-list/export.py`.')
    yield 'README.md',out.getvalue()


if __name__=='__main__':
    for name, content in produce():
        path=HERE/name
        if '--write' in sys.argv:
            with path.open('x') as f:
                f.write(content)
        check(path.read_text()==content, 'different export '+name)
        print('verified',name)
