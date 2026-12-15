import hashlib,random,subprocess,json,sys
from pathlib import Path
folder=Path(sys.argv[1]).resolve()
rng=random.Random(938122888)
def digest(b):
    return hashlib.sha256(b).hexdigest()
exe=folder/'probe-repeat'
image=digest(exe.read_bytes())
assert image==json.loads(exe.with_suffix('.build').read_text())['exe']
for i in range(180):
    base=rng.choice([0,2**64-128,219,7300])
    a=[base+x for x in (7,2,2,1)]
    b=[base+x for x in rng.choice([(0,5,11,31),(1,3,0,4),(7,7,1,1),(22,21,20,19),(0,127,100,87)])]
    readings=rng.choices(a+b,k=rng.randint(2,2500))
    if i%7==0:
        readings+=[0,(1<<64)-1]
    raw=('\n'.join(map(str,a+b+readings))+'\n').encode()
    expected=''.join(f'{readings.count(v)}\n' for v in (a[0],a[3],b[0],b[3])).encode()
    p=subprocess.run([exe], input=raw,capture_output=True,timeout=5)
    if p.stdout!=expected or p.stderr or p.returncode:
        raise ValueError((i,p.stdout,expected,p.stderr[:100]))
    print(json.dumps([i,image,digest(raw),digest(expected),digest(p.stdout)]))
