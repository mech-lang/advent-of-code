"""Replay the bound timing records without executing any participant."""
from pathlib import Path
import json,statistics as s,sys,math,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from protocol import WINDOWS,interval,record,seal,require,file_digest
from daily_collect import schedule

def replay(folder,pin,raw):
    q = json.loads((folder/'daily.json').read_text())
    require(seal(q) == pin, 'unexpected plan')
    require(raw == file_digest(folder/'raw.ndjson'), 'timing vector changed')
    cases=q['cases']
    require(q['rounds'] == 1000 and q['warmups'] == 6 and set(cases) == {'v05','v06','p01','p02'},'unexpected cohort')
    for name in ['protocol.py','daily_collect.py','reader.c']:
        require(file_digest(ROOT/name)==q['tools'][name],'unreviewed collector')
    a,b=cases['v05']['build'],cases['v06']['build']
    require(len({c['input'] for c in cases.values()}) == 1 and len({c['stdout'] for c in cases.values()}) == 1,'different work')
    require(len({c['exe'] for c in cases.values()}) == len(cases),'reuse of an executable')
    require(a.keys()==b.keys() and {k for k in a if a[k]!=b[k]} == {'compiler','exe','obj','object_sha256','bindings'},'unexpected change between builds')
    for k in ['v05','v06']:
        b=cases[k]['build']
        require(b['backend']=='cranelift' and b['profile']=='thin-general-indexed-v2'
                and b['obj']==b['object_sha256'] and b['exe']==cases[k]['exe']
                and b['source']==cases[k]['source']==file_digest(ROOT/'day1.mec'),'build changed')
        require(not any(t in sym for sym in b['imports'] for t in ('ranked','sort_ends','histogram','stdin_bytes')),'substitution')
    vals = {(w,k):[] for w in WINDOWS for k in cases}
    rows=iter(map(json.loads,(folder/'raw.ndjson').read_text().splitlines()))
    for event in schedule(q):
        row=next(rows,None)
        case=cases[event[-1]]
        require(row and len(row)==5 and type(row[2]) is int and row[2]>0,'missing or invalid timing')
        require(record(pin,event,seal(case),row[2],case['stdout'])==row,'changed identity, output or time')
        if event[0]>=0: vals[event[2],event[-1]].append(row[2])
    require(next(rows,None) is None,'extra record')
    for w in WINDOWS:
        for k in cases:
            xs=vals[w,k]
            require(len(xs)==q['rounds'],'wrong length')
            print(f'{w} {k} us min {min(xs)/1000:.3f} median {s.median(xs)/1000:.4f} q1/q3',*[round(n/1000,3)for n in s.quantiles(xs)[::2]])
        for other in ['p01','p02','v05']:
            x=vals[w,'v06']
            y=vals[w,other]
            ratios=[a/b for a,b in zip(x,y,strict=True)]
            pairs=[math.sqrt(a*b)for a,b in zip(ratios[::2],ratios[1::2],strict=True)]
            print(w,'v06 /',other,'ratio of medians',round(s.median(x)/s.median(y),6),'paired sign band',*[round(n,6)for n in interval(pairs,6)])
    return vals

if __name__=='__main__':
    replay(ROOT,*json.loads((ROOT/'pins.json').read_text()))
