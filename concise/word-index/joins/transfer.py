"""Validate and time the independent rank classifier with the existing launch-to-output probes."""
import csv
import json
from pathlib import Path
import random
import shutil
from statistics import median
import struct
import subprocess as sp
import sys
import time
from paired import interval, pt, read, require
from trace_positions import STAMPS, FIELDS
from transfer_cases import tier

SOURCES={'direct':('direct','stock'),'group':('tiers','stock'),'blocks':('tiers','split')}
# Use short and full local buffers, the first larger buffer, a larger owned
# buffer and the ordinary Unicode path. The input is supplied at run time.
CASES={'near':('ABCD',370,32),'far':('ABC',136521745133,64),
       'outside':('REDY',17441,65),'long':('ABC',28367241,512),
       'unicode':('αβγδε',821973,32),'tail':('ABCDEFGHIJKLMNOPQRSTUVWXYZ',513437,19)}
N=384
KEY='08-short' # staging directory for the diagnostic link adapter only
def cases():
    out={}
    for label,(code,start,n) in CASES.items():
        data=f'{code}\n{start}\n{n}\n'.encode()
        word=''.join(code[tier(i,len(code))-1] for i in range(start,start+n))
        out[label]=(data,(word+'\n'+code+'\n').encode())
    return out

def reference(root,arm):
    stem,name=SOURCES[arm]
    if name=='owned':
        info=read(root.parent/'controls'/'builds.json')['owned/direct']
        return dict(object=info['obj'],executable=info['exe'])
    return next(r for r in csv.DictReader((Path(__file__).resolve().parent.parent/'cuts'/(stem+'.csv')).read_text().splitlines()) if r['placement']==name)

def pin(root,folder,template,candidate=None):
    from trace_build import build
    ids={}
    for arm,(stem,name) in SOURCES.items():
        sol=folder/stem/name if name!="owned" else root.parent/"controls"/"owned"/"direct"
        project=sol.with_suffix('.project')
        ref=reference(root,arm)
        record=read(project/'thin-bindings.json')['codegen']
        require(record['backend']=='cranelift' and pt.file_digest(sol)==ref['executable']
            and pt.file_digest(project/'program.o')==ref['object']==record['object_sha256'],'wrong object')
        dest=root/arm
        wd=dest/KEY
        wd.mkdir(parents=True)
        shutil.copy(sol,wd/'solver')
        shutil.copytree(project,wd/'solver.project')
        info=dict(record,obj=ref['object'],exe=ref['executable'])
        (dest/'builds.json').write_text(json.dumps({'cases':{KEY:info}}))
        build(dest,candidate if name=='owned' else template,root/'probes'/arm,[KEY])
        path=root/'probes'/arm/'base'/KEY
        ids[arm]={f:pt.file_digest(path/f) for f in ('solver','trace','host.o','monitor.o','app/program.o')}
    (root/'ids.json').write_text(json.dumps(ids,indent=2)+'\n')

def schedule():
    rng=random.Random(640553)
    for r in range(-4,N,2):
        for label in rng.sample(list(CASES),len(CASES)):
            order=rng.sample(list(SOURCES),len(SOURCES))
            for reverse in [0,1]:
                for slot,arm in enumerate(order[::1-2*reverse]):
                    yield r+reverse,slot,label,arm

def run(root):
    images=read(root/'ids.json')
    env={'LC_ALL':'C','PATH':'/usr/bin:/bin','TMPDIR':'.','HOME':'.'}
    work=cases()
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(FIELDS)
    for r,slot,label,arm in schedule():
        wd=root/'probes'/arm/'base'/KEY
        inp,oracle=work[label]
        ids=images[arm]
        require(pt.file_digest(wd/'trace')==ids['trace'],'trace changed')
        start=time.perf_counter_ns()
        p=sp.run(['./trace'],cwd=wd,input=inp,capture_output=True,env=env,timeout=8)
        end=time.perf_counter_ns()
        require(p.returncode==0 and p.stdout==oracle and len(p.stderr)==112 and pt.file_digest(wd/'trace')==ids['trace'],'wrong result')
        out.writerow([r,slot,label,arm,ids['solver'],ids['trace'],pt.digest(inp),pt.digest(oracle),start,end,*struct.unpack('<14Q',p.stderr)])

def report(root):
    work=cases()
    images=read(root/'ids.json')
    for arm,(stem,name) in SOURCES.items():
        ref=reference(root,arm)
        require(images[arm]['solver']==ref['executable'] and images[arm]['app/program.o']==ref['object'],'trace binding')
        if name=='owned':
            host=read(root.parent/'controls'/'builds.json')['owned/direct']['host']
        else:
            host=read(Path(__file__).resolve().parent.parent/'first'/'builds.json')['cases'][KEY]['prebuilt_host_sha256']
        require(images[arm]['host.o']==host,'wrong runtime for profile')
    require(list(images)==list(SOURCES) and len({v['trace'] for v in images.values()})==len(SOURCES),'probe mismatch')
    obs={}
    with (root/'profile.csv').open() as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames==FIELDS,'profile schema')
        for row,(r,pos,label,arm) in zip(reader,schedule(),strict=True):
            require((int(row['round']),int(row['position']),row['dataset'],row['arm'])==(r,pos,label,arm),'order')
            require(row['exe']==images[arm]['solver'] and row['probe']==images[arm]['trace'] and
                row['input']==pt.digest(work[label][0]) and row['output']==pt.digest(work[label][1]),'binding')
            t={k:int(row[k]) for k in STAMPS+['start','end']}
            require(t['start']<=t['birth']<=t['entry']<=t['first_start']<=t['first_done']<=t['last_input']<=t['eof']
                <t['before_output']<=t['written']<=t['leave']<=t['end'] and t['bytes']==len(work[label][0]),'timestamps')
            if r>=0:obs[label,arm,r]=t['before_output']-t['eof']
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('case base arm base_ns arm_ns delta_ns lower ratio upper'.split())
    last=list(SOURCES)[-1]
    for label in CASES:
        for base,arm in [('direct','group'),('group',last),('direct',last)]:
            a=[obs[label,base,r] for r in range(N)]
            b=[obs[label,arm,r] for r in range(N)]
            out.writerow([label,base,arm,median(a),median(b),median(y-x for x,y in zip(a,b)),*interval([y/x for x,y in zip(a,b)],len(CASES)*3)])
def use_screen():
    SOURCES.pop('owned',None)
    SOURCES['blocks']=('tiers','split')

def use_release():
    SOURCES.pop('blocks',None)
    SOURCES['owned']=('direct','owned')

if __name__=='__main__':
    if sys.argv[1]=='release':
        use_release()
    elif sys.argv[1]!='screen':
        raise SystemExit('choose release or screen')
    {'pin':pin,'run':run,'report':report}[sys.argv[2]](*(Path(p).resolve() for p in sys.argv[3:]))
