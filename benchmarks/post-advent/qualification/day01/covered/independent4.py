from pathlib import Path
import json, hashlib, collections, subprocess, sys
import random
rng=random.Random(98814206)
d=Path(sys.argv[1]).resolve()
for t in range(160):
 keys=rng.sample(range(0,12000),k=rng.randint(6,1132))
 if t%3==1:keys=rng.sample(range(140,1900),k=len(keys))
 records=keys+rng.choices(keys,k=rng.randrange(11000))
 raw=[str(x) for x in records]
 if t%4==1:raw+=[str(rng.choice(keys)).zfill(32) for _ in range(8)]
 for _ in range(6):raw.insert(rng.randrange(len(raw)),rng.choice(['','noise','xx','1.7','+221','-0','18446744073709551616','🙂','４','\t',' ']))
 rng.shuffle(raw)
 sep='\n' if t%3 else '\r\n'
 data=(sep.join(raw)+(sep if t%2 else '')).encode()
 cnt=collections.Counter(int(n)for n in raw if n.isascii()and n.isdigit() and int(n)<2**64)
 rank=sorted(cnt,key=lambda n:(-cnt[n],n))
 expected=(str(__import__('math').prod(rank[:3]))+'\n'+str(__import__('math').prod(rank[-3:]))+'\n').encode()
 r=subprocess.run([d/'m1'],input=data,capture_output=True,timeout=5)
 if r.stdout!=expected or r.stderr or r.returncode:raise ValueError((t,r.stdout,r.stderr[:100],expected))
 print(json.dumps([t,len(data),hashlib.sha256(data).hexdigest(),hashlib.sha256(r.stdout).hexdigest(),hashlib.sha256(expected).hexdigest()]))
