"""Independent integer-to-symbol classifier with repeated square-root steps."""
import csv
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys


def digest(data):
    return sha256(data).hexdigest()


def tier(i,capacity):
    while i>capacity:
        x=math.isqrt(i)
        i=x-3 if x>4 else x+1
    return i


def examples():
    rng=random.Random(496403)
    for alphabet in ['ABC','ABCD','ABCΣ','CBAαβλ','ABCDE7890','abcdefghijklmnopqrstuv']:
        for n in [1,2,3,4,5,7,8,10,16,32,61,63,64,65,128,512]:
            start=rng.choice([1,16,20,25,rng.randint(300,10**12)])
            data=f'{alphabet}\n{start}\n{n}\n'.encode()
            expected=(''.join(alphabet[tier(i,len(alphabet))-1] for i in range(start,start+n))+ '\n' + alphabet + '\n').encode()
            yield data,expected

def run(root,compiler,workspace,config,source):
    root.mkdir(parents=True)
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('placement object executable tests digest'.split())
    for arm in ['stock','select','lane','pair','split','halves']:
        out=root/arm
        project=out.with_suffix('.project')
        subprocess.run([compiler,'build','--backend','cranelift','--host','thin','--keep-project',
                        '--offline','--profile','release','--workspace-root',workspace,'--config',config,
                        '--out',out,source],
                       env=dict(os.environ,MECH_EXPERIMENT_CHECK=arm),check=True,stdout=sys.stderr)
        image=digest(out.read_bytes())
        obj=digest((project/'program.o').read_bytes())
        code=json.loads((project/'thin-bindings.json').read_bytes())['codegen']
        assert code['backend']=='cranelift' and code['object_sha256']==obj
        pairs=[]
        for data,expected in examples():
            p=subprocess.run([out],input=data,capture_output=True,timeout=5)
            if p.returncode or p.stderr or p.stdout!=expected:
                raise ValueError((arm,data,p.returncode,p.stdout[:80],expected[:80],p.stderr))
            pairs.append(digest(data)+digest(expected))
        assert digest(out.read_bytes())==image
        writer.writerow([arm,obj,image,len(pairs),digest(''.join(pairs).encode())])

if __name__=='__main__':
    run(*[Path(x).resolve() for x in sys.argv[1:]])
