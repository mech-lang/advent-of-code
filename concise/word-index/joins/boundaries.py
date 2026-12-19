"""Independent checks for the generated rank classifiers including late failures."""
import csv, hashlib, json, math, os, random, subprocess as sp, sys
from pathlib import Path
from transfer_cases import digest

P=Path(__file__).resolve().parent
FORMS=['direct','tiers']
ARMS=['prior','owned']
SIZES=[1,2,3,4,5,6,7,8,9,15,16,29,31,32,33,60,61,62,63,64,65,66,67,68,127,128,
       129,252,253,254,255,256,257,258,259,260,511,512,513,1023,1024,1025,4097,65537]
MAX=2**64-1

def oracle(label,i):
    while i>len(label):
        root=math.floor(math.sqrt(float(i)))
        i=root-3 if root>4 else root+1
    return label[i-1]

def stream():
    rng=random.Random(4818274)
    for symbols in ['YXW','abcXYZ','abcd0123','The-quIck-brown-fox','Δαβγ','東ΣΩ猫']:
        for n in SIZES:
            if n>1025 and not symbols.isascii():continue
            start=rng.choice([1,7,24,82,511,2**54+1,MAX-n+1,rng.randint(1,MAX-n+1)])
            value=''.join(oracle(symbols,i) for i in range(start,start+n))
            yield 'valid', f'{symbols}\n{start}\n{n}\n',0,value+'\n'+symbols+'\n',''
    for n in [4,5,61,64,65,68,80,255,256,257,260,512,513,800]:
        for k in [0,1,2]:
            yield 'overflow', f'abc\n{MAX-n+2+k}\n{n}\n',1,'','arithmetic overflow\n'
        yield 'index', f'ABC\n0\n{n}\n',1,'','thin text position is out of range\n'
        yield 'unicode-index', f'βαγ\n0\n{n}\n',1,'','thin text position is out of range\n'
    yield 'empty-range', 'ABC\n1\n0\n',1,'','thin native entry failed\n'

def build(out,before,after,workspace,config):
    out.mkdir(parents=True)
    images={}
    for name,compiler in zip(ARMS,[before,after],strict=True):
        for form in FORMS:
            dest=out/name/form
            dest.parent.mkdir(exist_ok=True)
            src=P.parent/'cuts'/(form+'.mec')
            sp.run([compiler,'build','--offline','--keep-project','--workspace-root',workspace,
                    '--config',config,'--out',dest,'--profile','release','--backend','cranelift','--host','thin',src],
                    env={k:v for k,v in os.environ.items() if k!='MECH_EXPERIMENT_CHECK'}, check=True)
            project=dest.with_suffix('.project')
            facts=json.loads((project/'thin-bindings.json').read_bytes())['codegen']
            obj=digest((project/'program.o').read_bytes())
            assert facts['backend']=='cranelift' and facts['object_sha256']==obj
            images[name,form]=dict(compiler=digest(compiler.read_bytes()),source=digest(src.read_bytes()),
                host=facts['prebuilt_host_sha256'],obj=obj,exe=digest(dest.read_bytes()))
    (out/'builds.json').write_text(json.dumps({'/'.join(k):v for k,v in images.items()},indent=2)+'\n')

def identity(case,inputs,code,out,err):
    return [case,digest(inputs.encode()),str(code),digest(out.encode()),digest(err.encode())]

def observe(out):
    if not __debug__: raise RuntimeError("assertions required")
    images=json.loads((out/'builds.json').read_bytes())
    assert list(images)==[f'{arm}/{form}' for arm in ARMS for form in FORMS]
    failures=[]
    with (out/'cases.csv').open('x') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['variant','image','case','payload','code','stdout','stderr'])
        for variant in images:
            exe=out/variant
            image=digest(exe.read_bytes())
            assert image==images[variant]['exe']
            for case,inputs,code,output,error in stream():
                p=sp.run([exe],input=inputs.encode(),capture_output=True,timeout=10)
                writer.writerow([variant,image,case,digest(inputs.encode()),p.returncode,
                                 digest(p.stdout),digest(p.stderr)])
                if (code,output.encode(),error.encode())!=(p.returncode,p.stdout,p.stderr):
                    failures.append(dict(variant=variant, case=case, input=inputs,
                        expected=[code,output,error], actual=[p.returncode,p.stdout.decode(),p.stderr.decode()]))
            assert image==digest(exe.read_bytes())
    with (out/'errors.json').open('x') as f:
        json.dump(failures,f,indent=2)
        f.write('\n')
    print('Mismatched executions:',len(failures))
    return failures

def check(out):
    failures=observe(out)
    if failures: raise SystemExit(1)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    {'build':build,'check':check,'observe':observe}[sys.argv[1]](*[Path(x).resolve() for x in sys.argv[2:]])
