"""Check independent grouping problems and measure public and private inputs separately."""
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess as sp
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/s) for s in ('records','stages','cuts','reader','dispatch/tools')]
import measure
import trace_positions as stages
from paired import read, require, pt

ARMS=('stock','scale')
NAMES=('bands','swapped','wider','radial-bands','radial-swapped','radial-wider')
stages.ARMS=list(ARMS)

def digest(x):
    return hashlib.sha256(x).hexdigest()


def identity(obj,exe):
    asm=sp.check_output(['otool','-tvV',obj],text=True)
    code=read(obj.parent/'thin-bindings.json')['codegen']
    require(pt.file_digest(obj)==code['object_sha256'] and code['backend']=='cranelift','object identity')
    return dict(exe=pt.file_digest(exe),obj=pt.file_digest(obj),host=code['prebuilt_host_sha256'],
                instructions=sum(bool(line and line[0].isdigit()) for line in asm.splitlines()),
                packed_sqrt=asm.count('fsqrt.2d'),mul32=asm.count('mul.4s'),accumulate=asm.count('umlal.2d'))


def build(root, old, new, tree, config):
    for arm,cli in zip(ARMS,(old,new),strict=True):
        path=root/'public'/arm
        path.mkdir(parents=True)
        meta={}
        for name in NAMES:
            exe=path/name
            src=HERE/(name+'.mec')
            sp.run([cli,'build','--backend','cranelift','--host','thin','--keep-project','--offline',
                    '--workspace-root',tree,'--config',config,'--out',exe,src],check=True,stdout=sp.DEVNULL)
            meta[name]=dict(identity(exe.with_suffix('.project')/'program.o',exe),
                            compiler=pt.file_digest(cli),source=pt.file_digest(src))
        (root/'public'/(arm+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
    for arm in ARMS:
        exe=root/arm/'08-short'/'solver'
        print(arm,json.dumps(identity(exe.with_suffix('.project')/'program.o',exe),sort_keys=True))


def reference(name,first,count,width):
    symbols='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'[:width]
    scale,mod=(3,4) if name.endswith('wider') else (4,2)
    def bin_for(i):
        while i>width:
            if name.startswith('radial-'):
                i=int(math.sqrt(float(i)))
            i=(scale+i%mod)*(i//8)+1
        return symbols[i-1]
    data=f'{symbols}\n{first}\n{count}\n'.encode()
    answer=''.join(bin_for(i) for i in range(first,first+count))
    return data,(answer+'\n'+symbols+'\n').encode()


def examples(seed):
    rng=random.Random(int(seed))
    for start in (1,2,7,8,255,256,257,2**32,2**53-1,2**53,2**63,2**64-130):
        for width in (1,16,17):
            yield start,129,width
    for i in range(64):
        yield rng.randrange(1,2**64-9009),rng.choice([1,3,4,5,7,8,9,32,63,64,65,129,1001]),rng.randrange(1,53)


FIELDS='arm name exe id input status output error'.split()
def cases(root,run):
    builds={a:read(root/(a+'.json')) for a in ARMS}
    for name in NAMES:
        old,new=[builds[a][name] for a in ARMS]
        require(old['host']==new['host'] and old['source']==new['source']==pt.file_digest(HERE/(name+'.mec')),'changed source or host')
        paired=name.startswith('radial-') and name!='radial-wider'
        require((old['obj']!=new['obj'])==paired and (old['exe']!=new['exe'])==paired,'unexpected change '+name)
        for i,args in enumerate(examples((root/'seed.txt').read_text())):
            data,expected=reference(name,*args)
            for arm in ARMS:
                image=builds[arm][name]['exe']
                if run:
                    exe=root/arm/name
                    require(pt.file_digest(exe)==image,'wrong image')
                    result=sp.run([exe],input=data,capture_output=True,timeout=12)
                    require((result.returncode,result.stdout,result.stderr)==(0,expected,b''),
                            f'wrong result {name} {i} {arm} {result.returncode} {result.stderr[:96]}')
                    require(pt.file_digest(exe)==image,'image changed')
                yield [arm,name,image,i,digest(data),0,digest(expected),digest(b'')]


def check(root):
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(FIELDS)
    writer.writerows(cases(root,True))


def workloads():
    for count in measure.SIZES:
        for width in measure.WIDTHS:
            yield (count,width),reference(measure.PROGRAM,2**48+12345,count,width)


measure.ARMS=ARMS
measure.N=128
measure.SIZES=[257,16381,131071]
measure.WIDTHS=[5,16,33]
measure.PROGRAM='radial-bands'
measure.workload=workloads

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    {'build':build,'check':check,'measure':measure.run,'report':measure.report,
     'bind':stages.bind,'profile':stages.run,'summarize':stages.report}[sys.argv[1]](
         *(Path(s).resolve() for s in sys.argv[2:]))
