"""Independent recount from the physical order of the raw records.

No collector, timer, scheduling or scoring code imports. The primary verifier
separately reproduces every visit seal and exact randomized schedule.
"""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import accumulate
from math import comb
from pathlib import Path
from statistics import median
import csv, gzip, hashlib, json, sys

def check(ok):
    if not ok:
        raise ValueError('inconsistent record or comparison')

def sha(b):
    return hashlib.sha256(b).hexdigest()

def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode())

@lru_cache(None)
def rank(n):
    tails=accumulate(comb(n,i) for i in range(n//2))
    return max(i for i,v in enumerate(tails) if v*40*352 <= 2**n)

def stats(a,b):
    check(len(a)==len(b)==1024)
    r=[p/q for p,q in zip(a,b,strict=True)]
    def endpoints(values):
        k=rank(len(values))
        seq=sorted(values)
        return [seq[k],median(seq),seq[-1-k]]
    raw=endpoints(r)
    grouped=endpoints([median(r[i:i+32]) for i in range(0,1024,32)])
    flag='open'
    if raw[2]<1 and grouped[2]<1:flag='faster'
    if raw[0]>1 and grouped[0]>1:flag='slower'
    return [median(a)/1000,median(b)/1000,median(p-q for p,q in zip(a,b,strict=True))/1000,
            *raw,*grouped],flag

def read(p):
    return json.loads(p.read_bytes())

def audit(root,workfile):
    check(sha(workfile.read_bytes())=='3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861')
    work=read(workfile)['daily']
    pins=read(root/'pins.json')['visits']
    check(len(pins)==len(set(pins.values()))==32)
    rows=defaultdict(list)
    sides=Counter()
    count=0
    with gzip.open(root/'samples.ndjson.gz','rt') as stream:
        for tag,pin in pins.items():
            label=tag.split('-',1)[1]
            for i in range(-4,256):
                seen=set()
                for _ in range(4):
                    names=[]
                    block={}
                    for slot in range(4):
                        e,c,t,h,stamp=json.loads(next(stream))
                        round_no,d,mode,offset,key=e
                        if not slot:cell=(d,mode)
                        check(cell==(d,mode) and round_no==i and offset==slot and type(t) is int and t>0)
                        check(d in (1,8) and mode in ('launch','resident'))
                        day,version,kind=key.split('-')
                        check(day==f'{d:02}' and kind in ('m','c') and version in ('a','b'))
                        name=day+'-short' if kind=='m' else {1:'p01',8:'p24'}[d]
                        check(h==work[label][name]['stdout'] and stamp==digest([pin,[e,c,t,h]]))
                        names.append(version+kind)
                        block[version+kind]=t
                        count+=1
                    check(cell not in seen and set(names)=={'am','bm','ac','bc'})
                    check(names[0][0]==names[1][0] and names[0][1]==names[2][1])
                    seen.add(cell)
                    if i<0:continue
                    order='Mech first' if names[0].endswith('m') else 'C first'
                    k=(str(d),label,mode,order)
                    sides[k,names[0][0]]+=1
                    rows[k].append(block)
        check(stream.read()=='' and count==133120)
    check(len(rows)==32 and len(sides)==64 and set(sides.values())=={512})
    seen=set()
    decisions=Counter()
    def check_row(r):
        k=tuple(r[:4])
        check((k,r[4]) not in seen and k in rows)
        seen.add((k,r[4]))
        lhs,rhs={'before/C':('am','ac'),'after/C':('bm','bc'),
                 'after/before':('bm','am'),'C-repeat':('bc','ac')}[r[4]]
        values,decision=stats([b[lhs] for b in rows[k]],[b[rhs] for b in rows[k]])
        check(list(map(float,r[5:-1]))==values and decision==r[-1])
        decisions[(r[0],r[2],r[4],decision)]+=1
    with (root/'results.csv').open() as f:
        reader=csv.reader(f);next(reader)
        for r in reader:check_row(r)
    check(len(seen)==128)
    print('133120 raw records / 2048 warmups / 32 cells / 128 checks matched')
    print('512 times each version was run first per cell')
    for key,n in sorted(decisions.items()):print(*key,n)
if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
