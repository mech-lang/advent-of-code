"""Isolate host variants using a separate Mech text replacement command."""
import sys, json, os, csv, hashlib, time, subprocess as sp, shutil
from pathlib import Path
from random import Random
from statistics import median
from balanced_report import interval
from variants import host,sha
from transform_trial import workload,digest
sizes=(256,16384,65536,500003)
arms=['base','heap','copy','heap-copy','heap-copy-normal','heap-copy-speed','heap-copy-cold','direct']
def export(target):
    source=Path('streaming').resolve()
    command='transform'
    case=target/'programs'/(command+'-short')
    case.mkdir(parents=True)
    os.symlink(source/'frame.project',case/'solver.project')
    os.symlink(source/'frame',case/'solver')
    host.days[command]='line_small'
    pins={}
    identity=sha(source/'frame.project/program.o')
    for a in arms:
        root=Path('line-policy') if a.startswith('heap-copy-') else Path('line')
        obj=(root/a/'08-short/host.o') if a!='direct' else Path(sys.argv[3]).resolve()
        wd=target/a/(command+'-short')
        wd.mkdir(parents=True)
        host.link(command,wd,obj.read_bytes(),case.parent)
        assert sha(wd/'app/program.o')==identity
        exe=wd/'solver'
        if a=='direct': assert sha(exe)==sha(source/'direct')
        pins[a]={'exe':sha(exe),'obj':identity,'host':sha(obj)}
    (target/'pins.json').write_text(json.dumps(pins,indent=2)+'\n')
def records():
    rng=Random(712734)
    order=list(sizes)
    for i in range(-4,128,2):
        rng.shuffle(order)
        for n in order:
            arm=rng.sample(arms,len(arms))
            for j in range(2):
                for pos,a in enumerate(arm if not j else reversed(arm)):
                    yield n,i+j,pos,a
def run(target):
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('size round slot build image input output ns'.split())
    env=dict(PATH='/usr/bin:/bin', LC_ALL='C', HOME='.', TMPDIR='.')
    pins=json.loads((target/'pins.json').read_text())
    for n,i,pos,a in records():
        wd=target/a/'transform-short'
        exe=wd/'solver'
        image=sha(exe)
        assert pins[a]['exe']==image
        data,expect=workload(n)
        start=time.perf_counter_ns()
        p=sp.Popen(['./solver'],cwd=wd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env=env)
        result,err=p.communicate(data)
        elapsed=time.perf_counter_ns()-start
        if p.returncode or err or result!=expect or elapsed<=0 or sha(exe)!=image:
            raise ValueError((n,i,pos,a))
        out.writerow([n,i,pos,a,image,digest(data),digest(result),elapsed])
def report(target):
    pins=json.loads((target/'pins.json').read_text())
    expected={n:list(map(digest,workload(n))) for n in sizes}
    times={}
    assert set(pins)==set(arms) and len({v['obj'] for v in pins.values()})==1
    for rec,(n,i,slot,a) in zip(csv.DictReader((target/'times.csv').open()),records(),strict=True):
        assert list(rec.values())[:-1]==[str(n),str(i),str(slot),a,pins[a]['exe'],*expected[n]]
        assert int(rec['ns'])>0
        if i>=0:times[n,i,a]=int(rec['ns'])
    for n in sizes:
        for a in arms[1:]:
            pairs=[(times[n,i,'base'], times[n,i,a]) for i in range(128)]
            print(n,a,round(median(b-x for x,b in pairs)/1000,3),
                  *(round(v,5) for v in interval([b/x for x,b in pairs], len(sizes)*(len(arms)-1))))
if __name__=='__main__':
    {'export':export,'run':run,'report':report}[sys.argv[1]](Path(sys.argv[2]).resolve())
