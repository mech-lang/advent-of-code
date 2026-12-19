"""Exercise shared index consumers with independent u64 frequency oracles."""
from pathlib import Path
from collections import Counter
from math import prod
from hashlib import sha256
from random import Random
import subprocess as sp
import csv,json,sys

def digest(data):return sha256(data).hexdigest()

def run(advent,compiler,checkout,out,short,seed):
    corpus=advent/'benchmarks/post-advent/qualification/day01'
    out.mkdir(mode=0o700)
    programs={'day':short/'01-short/solver'}
    for name in ('equivalent1','probe-repeat','probe-keys','probe-range'):
        exe=out/name
        args=[compiler,'build','--backend','cranelift','--host','thin','--offline','--keep-project','--workspace-root',checkout,'--config',corpus/'run.mcfg','--out',exe,corpus/(name+'.mec')]
        sp.run(args,check=True,stdout=sp.DEVNULL,cwd=advent)
        programs[name]=exe
    images={name:digest(exe.read_bytes()) for name,exe in programs.items()}
    assert images['day']==json.loads((short/'builds.json').read_bytes())['cases']['01-short']['exe']
    rng=Random(seed)
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(('id','program','words','seed','exe','input','expected','received'))
    def check(name,data,expected,i):
        raw=('\n'.join(map(str,data))+('\n' if i%2 else '')).encode()
        expected=('\n'.join(map(str,expected))+'\n').encode()
        p=sp.run([programs[name]],input=raw,capture_output=True,timeout=8)
        assert (p.returncode,p.stdout,p.stderr)==(0,expected,b''),(name,i,p.returncode,p.stderr[:90],p.stdout[:90],expected)
        w.writerow((i,name,len(data),seed,images[name],digest(raw),digest(expected),digest(p.stdout)))
    for i in range(128):
        n=[9,254,255,256,257,258,259,260,261,262,263,264,1025,32769,65535,65536][i%16]
        base=[0,1<<33,1<<63,2**64-2048][i//16%4]
        domain=[base+x for x in [0,1,2,3,4,15,31,32,63,64,128,2047]]
        keys=rng.choices(domain,k=n)
        if i%5==0:keys.sort()
        if i%7==0:keys[:n//2]=[base+31]*(n//2)
        if i%11==0:keys[rng.randrange(n)]=(base+2048)%(1<<64)
        q=[base+31,base+31,base+32,base,(base-1)%(1<<64),base+2047,base+3,base+1]
        rng.shuffle(q)
        freq=Counter(keys)
        check('probe-repeat',q+keys,[freq[q[j]] for j in (0,3,4,7)],i)
        check('probe-keys',q[:4]+keys,[freq[v] for v in q[:4]],i)
        check('probe-range',keys,[freq[v] for v in (1,2,3,4)],i)
        values=rng.sample(range(0,4096),min(n,6+i*2))
        ids=values+rng.choices(values,k=n-len(values))
        rng.shuffle(ids)
        if i%4==1:ids[:len(values)]=values
        hist=Counter(ids)
        ranked=sorted(hist,key=lambda v:(-hist[v],v))
        answers=[prod(ranked[:3]),prod(ranked[-3:])]
        if i%3==1:ids[:0]=['','none','123abcd','18446744073709551616','-2']
        for name in ['day','equivalent1']:check(name,ids,answers,i)
    assert images=={name:digest(exe.read_bytes()) for name,exe in programs.items()}
if __name__=='__main__':run(*(Path(x).resolve() for x in sys.argv[1:6]),int(sys.argv[6]))
