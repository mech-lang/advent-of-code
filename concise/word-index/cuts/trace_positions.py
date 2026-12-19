"""Instrument Mech builds only. This is a diagnostic interval, not a peer score."""
from pathlib import Path
from random import Random
from statistics import median
import csv
import json
import os
import struct
import subprocess as sp
import sys
import time
from paired import inputs, read, require, interval, pt

ARMS = ['stock','select','lane','pair','split','halves']
KEY = '08-short'
STAMPS = 'entry first_start first_done last_input eof before_output written leave bytes reads writes instructions cycles birth'.split()
FIELDS = 'round position dataset arm exe probe input output start end'.split()+STAMPS
N=384

def bind(root, template):
    from trace_build import build
    images={}
    for name in ARMS:
        out=root/'instrumented'/name
        build(root/name,template,out,[KEY])
        wd=out/'base'/KEY
        images[name]={file:pt.file_digest(wd/file) for file in ('solver','app/program.o','host.o','monitor.o','trace')}
    (root/'probes.json').write_text(json.dumps(images,indent=2)+'\n')

def schedule():
    rng=Random(4272008)
    labels=list(inputs())
    for i in range(-4,N,2):
        for label in rng.sample(labels,len(labels)):
            order=rng.sample(ARMS,len(ARMS))
            for j in [0,1]:
                for place,arm in enumerate(order[::1-2*j]):
                    yield i+j,place,label,arm

def run(root, private):
    data = {}
    ref=inputs()
    images=read(root/'probes.json')
    for label, fixtures in ref.items():
        loc=private/'daily'/label
        b=(loc/'input'/'8').read_bytes()
        oracle=(loc/'answers'/KEY).read_bytes()
        require(pt.digest(b)==fixtures[KEY]['input'] and pt.digest(oracle)==fixtures[KEY]['stdout'],'different input or answer')
        data[label]=(b,oracle)
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(FIELDS)
    env=dict(PATH='/usr/bin:/bin',LC_ALL='C',HOME='.',TMPDIR='.')
    for r,pos,label,arm in schedule():
        wd=root/'instrumented'/arm/'base'/KEY
        inp,oracle=data[label]
        identity=images[arm]
        require(pt.file_digest(wd/'trace')==identity['trace'],'changed trace executable')
        start=time.perf_counter_ns()
        p=sp.run(['./trace'],cwd=wd,env=env,input=inp,capture_output=True,timeout=10)
        end=time.perf_counter_ns()
        require(p.returncode==0 and p.stdout==oracle and len(p.stderr)==112
                and pt.file_digest(wd/'trace')==identity['trace'],'probe failed')
        times=struct.unpack('<14Q',p.stderr)
        require(times[8]==len(inp),'delivery')
        out.writerow([r,pos,label,arm,identity['solver'],identity['trace'],pt.digest(inp),pt.digest(p.stdout),
                      start,end,*times])

def report(root):
    fixtures=inputs()
    probes=read(root/'probes.json')
    values={}
    for arm in ARMS:
        info=read(root/arm/'builds.json')['cases'][KEY]
        image=probes[arm]
        require(info['obj']==image['app/program.o'] and info['exe']==image['solver']
                and info['prebuilt_host_sha256']==image['host.o'] and image['trace']!=info['exe'],'wrong probe')
    with (root/'profile.csv').open() as f:
        stream=csv.DictReader(f)
        require(stream.fieldnames==FIELDS,'header')
        for row,(r,pos,d,a) in zip(stream,schedule(),strict=True):
            require((int(row['round']),int(row['position']),row['dataset'],row['arm'])==(r,pos,d,a),'schedule')
            require(row['exe']==probes[a]['solver'] and row['probe']==probes[a]['trace']
                    and row['input']==fixtures[d][KEY]['input'] and row['output']==fixtures[d][KEY]['stdout'],'identity')
            t={k:int(row[k]) for k in STAMPS+['start','end']}
            require(t['start']<=t['birth']<=t['entry']<=t['first_start']<=t['first_done']<=t['last_input']
                    <=t['eof']<t['before_output']<=t['written']<=t['leave']<=t['end'] and t['reads']>=2
                    and t['writes']==1 and min(t['bytes'],t['instructions'],t['cycles'])>0,'timestamp')
            if r>=0:
                values[d,a,r]=(t['before_output']-t['eof'],t['entry']-t['start'],t['instructions'])
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('dataset arm before_output_ns launch_to_entry_ns process_instructions delta_ns lower ratio upper'.split())
    for d in fixtures:
        ref=[values[d,'stock',i][0] for i in range(N)]
        for arm in ARMS:
            obs=[values[d,arm,i] for i in range(N)]
            vals=[o[0] for o in obs]
            pairs=list(zip(ref,vals,strict=True))
            out.writerow([d,arm,*[median(col) for col in zip(*obs)],median(y-x for x,y in pairs),
                          *interval([y/x for x,y in pairs],len(fixtures)*(len(ARMS)-1))])

if __name__=='__main__':
    {'bind':bind,'run':run,'report':report}[sys.argv[1]](*[Path(p).resolve() for p in sys.argv[2:]])
