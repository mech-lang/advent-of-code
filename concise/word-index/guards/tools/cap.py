"""Alternate public import choices on the same byte counter."""
import subprocess as sp
from pathlib import Path
import csv,random,hashlib,sys,time
from statistics import median
from balanced_report import interval

def build(folder):
    folder.mkdir(mode=0o700)
    for name, mask, extra in (
        ('base',0,[]),('errno',1,[]),('sig',2,[]),('read',4,[]),
        ('write',8,[]),('all',15,[]),('read-write',12,[]),
        ('lean',0,['-Wl,-no_function_starts','-Wl,-no_data_in_code_info']),
        ('extra',15,['-Wl,-no_function_starts','-Wl,-no_data_in_code_info'])):
        dest=folder/name
        dest.mkdir()
        sp.run(['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0','-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols','-O2',f'-DMODE={mask}',*extra,'cap.c','-o',dest/'solver'],check=True)
        print(name,sp.check_output(['nm','-u',dest/'solver'],text=True).split())

def image(exe):
    return hashlib.sha256(exe.read_bytes()).hexdigest()

def run(folder):
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','HOME':'.','TMPDIR':'.'}
    images={p.name:image(p/'solver') for p in sorted(folder.iterdir()) if p.is_dir()}
    assert len(images)==9
    rng=random.Random(728921)
    arms=list(images)
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('round slot arm image ns'.split())
    for i in range(-4,768,2):
        data=bytes(range(256))*32
        answer=f'{len(data)}\n'.encode()
        rng.shuffle(arms)
        for j in range(2):
            for slot,name in enumerate(arms if not j else reversed(arms)):
                wd=folder/name
                start=time.perf_counter_ns()
                p=sp.Popen(['./solver'],cwd=wd,env=env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True)
                out,err=p.communicate(data)
                ns=time.perf_counter_ns()-start
                if out!=answer or p.returncode or err or ns<=0: raise ValueError(name)
                w.writerow([i+j,slot,name,images[name],ns])
    assert all(image(folder/k/'solver')==v for k,v in images.items())

def report(file):
    data={}
    for r in csv.DictReader(file.open()):
        if int(r['round'])<0:continue
        data.setdefault(r['arm'],[]).append(int(r['ns']))
    assert len(data)==9 and all(len(v)==768 for v in data.values())
    for name in sorted(data):
        pairs=list(zip(data['base'], data[name]))
        print(name,round(median(y-x for x,y in pairs)/1000,3),*[round(x,5) for x in interval([y/x for x,y in pairs],8)])

if __name__=='__main__':
    {'build':build,'run':run,'report':report}[sys.argv[1]](Path(sys.argv[2]))
