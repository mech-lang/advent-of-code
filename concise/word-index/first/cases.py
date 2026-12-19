"""Exact independent checks, including successful first results with failing suffixes."""
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

def digest(data):
    return hashlib.sha256(data).hexdigest()

def cases():
    missing=(1, b'', b'thin native entry failed\n')
    overflow=(1, b'', b'arithmetic overflow\n')
    ok=lambda x:(0,f'{x}\n'.encode(),b'')
    for count in [1,2,3,4,5,100,512]:
        data = b'1\n'*count
        yield 'estimate',data,ok(3) if count>2 else missing
        yield 'all',data,ok(max(0,count-2))
        yield 'late-read',data,missing
        yield 'underflow',data,overflow if count>2 else ok(1)
        for name,bad in [('zero',b'0'),('overflow',b'18446744073709551615')]:
            yield name,data,ok(1)
            yield name,data+bad+b'\n',overflow
    for text,answer in [('',None),('e',None),('BBC',2),('A',1),('AB',1),('B',3),
                        ('A\u0301B',3),('A\n\u0301C',2),('ᄃA',1),('ωB',3),('♥A\nB',1)]:
        yield 'unicode',text.encode(),missing if answer is None else ok(answer)
    rng=random.Random(398102)
    for limit in [1,2,3,19,256,257,65537,1000000]:
        for threshold in [0,limit//2,limit-1,limit,limit+1,rng.randrange(limit)]:
            yield 'crossing',f'{limit}\n{threshold}\n'.encode(),ok(threshold+1) if threshold<limit else missing

def check(first,second):
    for folder in (first,second):
        for test in sorted({t for t,_,_ in cases()}):
            exe=folder/test
            signatures=[]
            build=json.loads((folder/(test+'.project')/'thin-bindings.json').read_bytes())['codegen']
            obj=digest((folder/(test+'.project')/'program.o').read_bytes())
            image=digest(exe.read_bytes())
            if build['object_sha256']!=obj or build['backend']!='cranelift':
                raise ValueError('unverified image')
            for name,data,expected in cases():
                if name!=test:continue
                p=subprocess.run([exe],input=data,capture_output=True,timeout=5)
                if expected!=(p.returncode,p.stdout,p.stderr):
                    raise ValueError((test,len(data),p.returncode,p.stdout[:20],p.stderr,expected))
                signatures.append([digest(data),p.returncode,digest(p.stdout),digest(p.stderr)])
            if digest(exe.read_bytes())!=image:raise ValueError('image changed')
            print(json.dumps(dict(arm=folder.name, case=test, image=image, obj=obj, host=build['prebuilt_host_sha256'],
                                  source=digest((folder/(test+'.mec')).read_bytes()), checks=signatures)))
if __name__=='__main__':
    check(*(Path(p).resolve() for p in sys.argv[1:]))
