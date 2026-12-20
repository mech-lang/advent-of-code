"""Secondary diagnostic. Two temporary instrumented copies per day. No C peer."""
import csv, gzip, json, random, shutil, sys
from pathlib import Path
from statistics import median
from collections import defaultdict
from paired import inputs, pt, read, require
from balanced_report import interval
import trace_build
import trace_run as probe

HERE=Path(__file__).resolve().parent
APPS=read(HERE/'images.json')
DAYS=('01-short','08-short')
N=512
def order():
    rng=random.Random(2026122019)
    keys=[(day,mode) for day in DAYS for mode in ('launch','resident')]
    for i in range(-4,N,2):
        reverse={k:rng.randrange(2) for k in keys}
        for side in range(2):
            rng.shuffle(keys)
            for j,(day,mode) in enumerate(keys):
                arms=('before','after')
                if reverse[day,mode]^side:arms=arms[::-1]
                for pos,arm in enumerate(arms):
                    yield i+side,j*2+pos,day+'-'+arm,mode

def prepare(apps,stock,candidate,private,work,variants=None):
    work.mkdir(mode=0o700)
    for leaf in ('answers','input','base'):(work/leaf).mkdir()
    manifest={}
    variants=variants or [(a,h,apps.parent/a) for a,h in [('before',stock),('after',candidate)]]
    for arm,host,linked in variants:
        projects=work/(arm+'-programs')
        projects.mkdir()
        (projects/'builds.json').write_text(json.dumps(dict(cases=APPS[arm])))
        for app in DAYS:
            (projects/app).mkdir()
            (projects/app/'solver.project').symlink_to(apps/app/'solver.project',target_is_directory=True)
            (projects/app/'solver').symlink_to(linked/app/'solver')
        trace_build.build(projects,host,work/arm,DAYS)
        for app in DAYS:
            key=app+'-'+arm
            d=str(int(app[:2]))
            src=private/'daily/original'
            shutil.copyfile(src/'input'/d,work/'input'/d)
            shutil.copyfile(src/'answers'/app,work/'answers'/key)
            binary=work/arm/'base'/app
            binary.rename(work/'base'/key)
            manifest[key]=pt.file_digest(work/'base'/key/'trace')
    (work/'trace.json').write_text(json.dumps(manifest,indent=2)+'\n')

def collect(trial,work):
    manifest=read(work/'trace.json')
    require(all(pt.file_digest(work/'base'/k/'trace')==h for k,h in manifest.items()),'changed diagnostic')
    probe.KEYS=[d+'-'+a for d in DAYS for a in APPS]
    probe.schedule=order
    data=inputs()['original']
    probe.inputs=lambda:{k:data[k[:8]] for k in probe.KEYS}
    probe.profile(trial,work,work)

def report(folder,comparisons=None):
    comparisons=comparisons or [("before","after")]
    inputs0=inputs()["original"]
    evidence=read(folder/'trace.json')
    time=defaultdict(list)
    with gzip.open(folder/'traces.csv.gz','rt') as f:
        for (i,j,key,mode),row in zip(order(),csv.DictReader(f),strict=True):
            require([str(i),str(j),key,mode]==[row[k] for k in probe.FIELDS[:4]],'changed sequence')
            name,arm=key.rsplit('-',1)
            require(row['image']==evidence[key]!=row['release']==APPS[arm][name]['exe'],'image')
            ref=inputs0[name]
            require(row['input']==ref['input'] and row['stdout']==ref['stdout'],'work changed')
            t={k:int(row[k]) for k in probe.TICKS}
            starts=['begin','birth','entry','first_start','first_done','body_done','eof','send','wrote','leave','end']
            require(all(t[a]<=t[b] for a,b in zip(starts,starts[1:])) and t['writes']==1 and
                    t['begin']<=t['start']<=t['body_done'] and t['send']<=t['receipt']<=t['end'],'clock order')
            if mode=='resident':
                require(t['reads']>=3 and t['first_done']<=t['start'],'readiness')
            if i>=0:
                for metric,lo,hi in [('setup','entry','first_start'),('work','eof','send')]:
                    time[name,mode,metric,arm].append(t[hi]-t[lo])
    wr=csv.writer(sys.stdout,lineterminator='\n')
    wr.writerow(['app','window','phase']+(['control','treatment'] if len(comparisons)>1 else [])+
                'before_ns after_ns delta_ns lower ratio upper'.split())
    for name in DAYS:
        for mode in ('launch','resident'):
            for metric in ('setup','work'):
                for pair in comparisons:
                    x,y=[time[name,mode,metric,arm] for arm in pair]
                    require(len(x)==len(y)==N and min(x+y)>0,'invalid counter')
                    wr.writerow([name,mode,metric,*(pair if len(comparisons)>1 else ()),
                                 median(x),median(y),median([b-a for a,b in zip(x,y)]),
                                 *interval([b/a for a,b in zip(x,y)],8*len(comparisons))])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    inputs0=inputs()['original']
    {'prepare':prepare,'run':collect,'report':report}[sys.argv[1]](*(Path(a).resolve() for a in sys.argv[2:]))
