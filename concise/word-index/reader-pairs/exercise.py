"""Fresh development cases, literal answers and strict malformed-input tests."""
import csv, hashlib, random, runpy, subprocess as sp, sys
from pathlib import Path
from paired import read, require, pt, inputs
from check import QUAL

HERE=Path(__file__).resolve().parent
def cases(seed):
    g=runpy.run_path(str(QUAL/'seven-days/check.py'))
    rng=random.Random(seed)
    for day,fn in [(1,'inventory'),(1,'trials'),(8,'password')]:
        for i in range(64):
            s,result=g[fn](rng,i)
            if i%3==1:s=s.replace('\n','\r\n')
            data=(s+['','\n','\r\n'][i%3]).encode()
            expected=(''.join(str(n)+'\n' for n in result)).encode()
            yield f'{day:02}-short',fn,data,expected
    for n in [*range(1,132),255,256,257,511,512,1023,4095,4096,8192,16382,16383,16384,16385,65535]:
        for key,head in [('fields-short',b'a\nb\nc\n'),('01-short',b'1\n2\n3\n'),('08-short',b'abc\n7\n2\n')]:
            data=head+b'x'*max(0,n-len(head))
            index=rng.randrange(len(data))
            yield key,'invalid-tail',data+b'\xff',None
            yield key,'invalid-interior',data[:index]+b'\x80'+data[index+1:],None
        for label in ['雪','é','👨‍👧','e\u0301']:
            yield 'fields-short','unicode',('z'*n+' '+label+'\r\nb\nc\n').encode(),(label+'|c\n3\n').encode()
    for s in [b'a\nb\nc\nd\n',b'\r\nx a \r\nb\r\n\r\ny c\t\r\n']:
        yield 'fields-short','fields',s,b'a|c\n'+str(sum(bool(x) for x in s.splitlines())).encode()+b'\n'
    for n in [1,2,3,7,31,63,64,65,255,4096,16384,16385]:
        for seed in ['ABCDEFG','αβγδε','ABC雪','🙂✈️🙃']:
            chars=['🙂','✈️','🙃'] if seed=='🙂✈️🙃' else list(seed)
            start=rng.randrange(1,10000)
            def tier(i):
                from math import isqrt
                while i>len(chars):
                    r=isqrt(i)
                    i=r-3 if r>4 else r+1
                return chars[i-1]
            data=f'{seed}\n{start}\n{n}\n'.encode()
            yield 'direct-short','tiers',data,(''.join(tier(start+i) for i in range(n))+'\n'+seed+'\n').encode()

def run(work,seed):
    images=read(HERE/'images.json')
    more=read(HERE/'controls.json')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('index arm key category exe input status stdout stderr'.split())
    for index,(key,kind,data,expect) in enumerate(cases(seed)):
        result=None
        for arm in ('before','after'):
            exe=work/arm/key/'solver'
            h=pt.file_digest(exe)
            require(h=={**images[arm],**more[arm]}[key]['exe'],'wrong solver')
            p=sp.run([exe],input=data,capture_output=True,timeout=15,env={})
            values=(p.returncode,p.stdout,p.stderr)
            good=(values==(0,expect,b'') if expect is not None else
                  p.returncode==1 and not p.stdout and b'UTF-8' in p.stderr)
            require(good and (result is None or result==values) and h==pt.file_digest(exe),
                    f'{key} {arm} {index} {kind} status={p.returncode} {p.stderr[:80]}')
            result=values
            out.writerow([index,arm,key,kind,h,pt.digest(data),p.returncode,pt.digest(p.stdout),pt.digest(p.stderr)])

if __name__=='__main__':run(Path(sys.argv[1]).resolve(),int((HERE/'seed.txt').read_text()))
