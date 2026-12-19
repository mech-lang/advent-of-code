"""Paired fresh process comparisons on public programs. No peer comparisons."""
import csv
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path
from statistics import median
from balanced_report import interval
from cases import digest

N=128
ARMS=['old','early-test']
FIELDS='test round position arm exe input output ns'.split()

def workloads():
    for limit in [64,1_000_000,10_000_000]:
        for label,threshold in [('first',0),('mid',limit//2),('last',limit-1)]:
            yield f'crossing-{label}-{limit}', f'{limit}\n{threshold}\n'.encode(), f'{threshold+1}\n'.encode()
    for n in [1024,1048576]:
        for label,patterns in [('first',b'YZXX'),('middle',b'YYXX'),('last',b'XXXX')]:
            signal=patterns*(n//4)+b'\n'
            answer=n//4+42 if label!='last' else 42
            chosen=1 if label=='first' else (2 if label=='middle' else 3)
            yield f'peaks-{label}-{n}',signal,f'{answer}\n{n+chosen}\n'.encode()

def schedule():
    rng=random.Random(1812905)
    labels=[w[0] for w in workloads()]
    for start in range(-4,N,2):
        for label in rng.sample(labels,len(labels)):
            order=rng.sample(ARMS,len(ARMS))
            for j in [0,1]:
                for pos,arm in enumerate(order[::1-2*j]):
                    yield label,start+j,pos,arm

def images(folder):
    queries=[json.loads(s) for s in (folder/'query-checks.ndjson').read_text().splitlines()]
    signals=[json.loads(s) for s in (folder/'early-controls.ndjson').read_text().splitlines()]
    result={(r['case'],r['arm']):r['image'] for r in queries if r['case']=='crossing'}
    for r in signals:
        name,arm=r['command'].split('-')
        if name=='peaks':
            result[name,{'stream':'old','early':'early-test'}[arm]]=r['exe']
    assert len(result)==4 and len(set(result.values()))==4
    return result

def run(folder):
    stamps=images(folder)
    inputs={label:(data,ref,digest(data),digest(ref)) for label,data,ref in workloads()}
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(FIELDS)
    env=dict(LC_ALL='C',PATH='/usr/bin:/bin',HOME='.',TMPDIR='.')
    for label,r,pos,arm in schedule():
        name=label.split('-')[0]
        path=folder/arm/name
        data,answer,sha,ref=inputs[label]
        image=stamps[name,arm]
        if digest(path.read_bytes())!=image:raise ValueError(path)
        start=time.perf_counter_ns()
        p=subprocess.Popen(['./'+name],cwd=path.parent,stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        out,err=p.communicate(data)
        elapsed=time.perf_counter_ns()-start
        if p.returncode or err or out!=answer or elapsed<=0 or digest(path.read_bytes())!=image:
            raise ValueError((path,label,r,p.returncode,out[:100],err[:100]))
        writer.writerow((label,r,pos,arm,image,sha,ref,elapsed))

def report(folder):
    stamps=images(folder)
    cases={label:(digest(data),digest(out)) for label,data,out in workloads()}
    samples={}
    with (folder/'times.csv').open() as f:
        reader=csv.DictReader(f)
        assert reader.fieldnames==FIELDS
        for record,(label,r,pos,arm) in zip(reader,schedule(),strict=True):
            name=label.split('-')[0]
            expected=[label,str(r),str(pos),arm,stamps[name,arm],*cases[label]]
            assert list(record.values())[:-1]==expected and int(record['ns'])>0
            if r>=0:
                samples[label,r,arm]=int(record['ns'])
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('test old_us new_us delta_us lower ratio upper'.split())
    for label in cases:
        x,y=([samples[label,r,a] for r in range(N)] for a in ARMS)
        pairs=list(zip(x,y,strict=True))
        writer.writerow((label,median(x)/1000,median(y)/1000,median(b-a for a,b in pairs)/1000,
                         *interval([b/a for a,b in pairs],len(cases))))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable checks')
    {'run':run,'report':report}[sys.argv[1]](Path(sys.argv[2]).resolve())
