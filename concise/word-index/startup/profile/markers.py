"""Separate, untimed-by-the-study investigation. Parent timestamps dyld log receipt."""
import csv
from hashlib import sha256
import os
from pathlib import Path
import random
from statistics import median
import struct
import subprocess as sp
import sys
import time

def trace(folder, mode, data, oracle):
    env = {'PATH':'/usr/bin:/bin', 'LC_ALL':'C','HOME':'.','TMPDIR':'.'}
    if mode != 'quiet':
        env.update(DYLD_PRINT_INITIALIZERS='1')
    if mode == 'bindings':
        env.update(DYLD_PRINT_BINDINGS='1')
    stamps={}
    fd, send=os.pipe()
    start=time.perf_counter_ns()
    p=sp.Popen(['./traced'],cwd=folder,env=env,stdin=fd,stdout=sp.PIPE,stderr=sp.PIPE,
               bufsize=0,start_new_session=True)
    spawned=time.perf_counter_ns()
    os.close(fd)
    assert os.write(send,data)==len(data)
    os.close(send)
    chunks=[]
    while True:
        buf=os.read(p.stderr.fileno(),16384)
        stamp=time.perf_counter_ns()
        if not buf:break
        chunks.append(buf)
        if b'/bind#0>' in buf: stamps.setdefault('first_bind',stamp)
        if b'fixup: traced/' in buf: stamps['last_fixup']=stamp
        if b'running initializer ' in buf: stamps.setdefault('first_init',stamp)
        if b'/libsystem_trace.dylib' in buf and b'running initializer ' in buf:stamps['trace_init']=stamp
        if b'running initializer ' in buf:stamps['last_init']=stamp
    result=p.stdout.read()
    assert p.wait(timeout=10)==0 and oracle==result
    p.stdout.close()
    p.stderr.close()
    end=time.perf_counter_ns()
    err=b''.join(chunks)
    birth,enter,leave,*rest=struct.unpack('<8Q',err[-64:])
    assert start<=birth<=enter<=leave<=end
    logs=err[:-64]
    if mode=='quiet': assert not logs
    else: assert b'running initializer ' in logs and b'libSystem.B.dylib' in logs
    return [birth-start,spawned-start,*[stamps.get(k,start)-start for k in
        ('first_bind','last_fixup','first_init','trace_init','last_init')],enter-start,
        leave-enter,end-leave,end-start,logs.count(b'<traced/bind#'),logs.count(b'running initializer '),*rest]

def run(scratch):
    src=(scratch/'input').read_bytes()
    answers={'count':f"{len(src)}\n".encode(),'program':(scratch/'answer').read_bytes()}
    arms=[(arm,mode) for arm in answers for mode in ['quiet','init','bindings']]
    images={k:sha256((scratch/k/'traced').read_bytes()).hexdigest() for k in answers}
    table=csv.writer(sys.stdout,lineterminator='\n')
    table.writerow("round slot arm mode image input answer birth spawn first_bind last_fixup first_init trace_init last_init enter main after total imports initializers user_ticks system_ticks pageins instructions cycles".split())
    rng=random.Random(5277661)
    for r in range(-4,256,2):
        rng.shuffle(arms)
        for j in range(2):
            for slot,(arm,mode) in enumerate(reversed(arms) if j else arms):
                answer=answers[arm]
                t=trace(scratch/arm,mode,src,answer)
                table.writerow([r+j,slot,arm,mode,images[arm],sha256(src).hexdigest(),sha256(answer).hexdigest(),*t])
    assert all(sha256((scratch/k/'traced').read_bytes()).hexdigest()==s for k,s in images.items())

def summarize(file):
    rows=list(csv.DictReader(file.open()))
    assert len(rows)==1560
    w=csv.writer(sys.stdout,lineterminator='\n')
    keys="birth spawn first_bind last_fixup first_init trace_init last_init enter main after total imports initializers".split()
    w.writerow(['arm','mode',*keys])
    for a in ['program','count']:
        for m in ['quiet','init','bindings']:
            obs=[r for r in rows if r['arm']==a and r['mode']==m and int(r['round'])>=0]
            assert sorted(int(r['round']) for r in obs)==list(range(256))
            w.writerow([a,m,*[round(median(int(r[k]) for r in obs)/(1000 if i<11 else 1),3)
                              for i,k in enumerate(keys)]])
if __name__=='__main__':
    if sys.argv[1]=='summary':summarize(Path(sys.argv[2]))
    else:run(Path(sys.argv[1]))
