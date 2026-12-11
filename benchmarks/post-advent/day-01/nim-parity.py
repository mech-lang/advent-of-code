import argparse
import json
from pathlib import Path
from random import Random
from statistics import median
from measure import answer, capture, values
from hashlib import sha256

p=argparse.ArgumentParser()
p.add_argument('puzzle',type=Path)
p.add_argument('example',type=Path)
p.add_argument('--rounds',type=int,default=101)
p.add_argument('programs',nargs='+',help='name=executable with stdin and two answers')
args=p.parse_intermixed_args()
programs={k:Path(v).resolve(strict=True) for k,v in (s.split('=',1) for s in args.programs)}
cwd=Path.cwd()
rng=Random(1201)
results={}
bootstrap=Random(1201)
for name,f in [('puzzle',args.puzzle),('example',args.example)]:
    data=b''.join(s+b'\n' for s in f.read_bytes().split())
    expected=answer(data)
    samples={k:[] for k in programs}
    for i in range(-4,args.rounds):
        for k in rng.sample(list(programs),len(programs)):
            r,ms=capture([str(programs[k])],cwd,data)
            observed=values(r.stdout.decode(),'','')
            if (r.returncode,r.stderr,observed)!=(0,b'',expected):
                raise ValueError((k,name,r,expected,observed))
            if i>=0:
                samples[k].append(round(ms,6))
    medians={k:median(v) for k,v in samples.items()}
    ratios={k:median(a/b for a,b in zip(v,samples['nim'])) for k,v in samples.items()}
    paired=[x/y for x,y in zip(samples['compiled'],samples['nim'])]
    estimates=sorted(median(bootstrap.choices(paired,k=len(paired))) for _ in range(5000))
    results[name]=dict(compiled_paired_bootstrap_95_ci=[estimates[125],estimates[4874]],
                       compiled_paired_faster_count=sum(x<1 for x in paired),
                       bytes=len(data),sha256=sha256(data).hexdigest(),answers=expected,
                       samples_ms=samples,median_ms=medians,median_paired_ratio_to_nim=ratios)
    print(name,medians,ratios,flush=True)
Path('nim-parity.json').write_text(json.dumps(dict(rounds=args.rounds,warmups=4,window='launch to exit',cases=results),indent=2)+'\n')
