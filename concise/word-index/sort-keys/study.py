"""Public checks of stable position sorting and a separate scale experiment."""
from hashlib import sha256
from pathlib import Path
from random import Random
import csv
import itertools
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/d) for d in ('records','stages','reader')]
import measure
from paired import require, read, pt

ARMS = ('base','keys')
EXAMPLES = ('events','queues','serial')
def sha(data):
    return sha256(data).hexdigest()


def build(root, old, new, tree, config):
    for arm, compiler in zip(ARMS,(old,new),strict=True):
        folder = root/arm
        folder.mkdir(parents=True)
        manifest = {}
        for program in EXAMPLES:
            exe = folder/program
            src = HERE/(program+'.mec')
            subprocess.run([compiler,'build','--backend','cranelift','--host','thin',
                            '--offline','--keep-project','--workspace-root',tree,
                            '--config',config,'--out',exe,src],check=True,stdout=subprocess.DEVNULL)
            project = exe.with_suffix('.project')
            code = read(project/'thin-bindings.json')['codegen']
            obj = project/'program.o'
            require(code['backend']=='cranelift' and pt.file_digest(obj)==code['object_sha256'],'backend')
            imports = subprocess.check_output(['nm','-u',obj],text=True).split()
            require('_mech_thin_sort_indices' in imports,'expected native stable sort')
            manifest[program] = dict(compiler=pt.file_digest(compiler),source=pt.file_digest(src),
                                     exe=pt.file_digest(exe),object_size=obj.stat().st_size,
                                     imports=sorted(imports),code=code)
        (root/(arm+'.json')).write_text(json.dumps(manifest,indent=2)+'\n')


def render(values):
    return ''.join(str(n)+'\n' for n in values).encode()


def oracle(name, values):
    error = b'position outside the collection\n'
    unequal = b'table columns must have equal length\n'
    if name == 'serial':
        if not values:
            return 1,b'',error
        if len(set(values)) != len(values):
            return 1,b'',unequal
        a,b=values[0],values[-1]
        return 0,render([a,b,max(values),min(values),b,a]),b''
    if len(values)<8:
        return 1,b'',error
    groups,badges=values[:4],values[4:8]
    if len(set(badges))!=4:
        return 1,b'',unequal
    order=sorted(range(4),key=lambda i:-groups[i])
    answer=[badges[i] for i in order]
    if name=='events':
        answer=answer[:2]+[badges[0],badges[-1]]
    return 0,render(answer),b''


def cases(seed):
    rnd=Random(int(seed))
    for n in [0,1,2,3,4,5,12,31,63,64,65,127,128,129,255,1023,4097]:
        for step in [1,17,1<<38]:
            x=[2**64-1-step*i for i in range(n)]
            rnd.shuffle(x)
            yield 'serial',x
            if x:
                yield 'serial',x+[x[0]]
    for name in ('events','queues'):
        for g in itertools.product(range(3),repeat=4):
            yield name, [*g,*rnd.sample([0,1,2**63,2**64-1],4)]
        for n in range(8):
            yield name, list(range(n))
        for _ in range(16):
            yield name,rnd.choices(range(3),k=8)


FIELDS='program case arm input status stdout stderr image'.split()
def rows(root, run):
    images={a:read(root/(a+'.json')) for a in ARMS}
    for name in EXAMPLES:
        x,y=(images[a][name] for a in ARMS)
        require(x['source']==y['source']==pt.file_digest(HERE/(name+'.mec')),'source')
        require(x['imports']==y['imports'] and x['imports'].count('_mech_thin_sort_indices')==1,'imports')
        require(x['exe']!=y['exe'] and x['code']['backend']==y['code']['backend']=='cranelift','builds')
        require(dict(x['code'],object_sha256=y['code']['object_sha256'])==y['code'],'other changes')
    for i,(name,v) in enumerate(cases((root/'seed.txt').read_text())):
        data=render(v)
        status,stdout,stderr=oracle(name,v)
        for a in ARMS:
            exe=root/a/name
            image=images[a][name]['exe']
            if run:
                require(pt.file_digest(exe)==image,'executable')
                proc=subprocess.run([exe],input=data,capture_output=True,timeout=20)
                require((proc.returncode,proc.stdout,proc.stderr)==(status,stdout,stderr),
                        f'unexpected result {i} {name} {a} {proc.returncode} {proc.stderr!r}')
                require(pt.file_digest(exe)==image,'changed executable')
            yield [name,i,a,sha(data),status,sha(stdout),sha(stderr),image]


def checks(root):
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(FIELDS)
    w.writerows(rows(root,True))


def workload():
    rnd=Random(402193)
    for n in measure.SIZES:
        for step in measure.WIDTHS:
            values=list(range(0,n*step,step))
            rnd.shuffle(values)
            status,out,err=oracle('serial',values)
            require(status==0 and not err,'expected complete output')
            yield (n,step),(render(values),out)


def settings():
    measure.SIZES=[127,4093,65539]
    measure.WIDTHS=[1,257,2**32]
    measure.N=128
    measure.PROGRAM='serial'
    measure.ARMS=ARMS
    measure.workload=workload


if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    settings()
    {'build':build,'check':checks,'measure':measure.run,'report':measure.report}[sys.argv[1]](
        *(Path(p).resolve() for p in sys.argv[2:]))
