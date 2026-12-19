"""Paired first-output diagnostics on public rank lookups, with untouched application code."""
from pathlib import Path
import csv, hashlib, json, random, struct, subprocess as sp, sys, time
from statistics import median

PATH=Path(__file__).resolve().parent
for d in ['joins','stages','cuts']:
    sys.path.insert(0,str(PATH.parent/d))
from paired import pt, read, require, interval
from trace_positions import FIELDS,STAMPS
import boundaries

ARMS=['base','reserve','tail']
PAIRS=[('base','reserve'),('base','tail'),('reserve','tail')]

def extend():
    ARMS[:]=['base','tail','extend','both']
    PAIRS[:]=[('base','tail'),('base','extend'),('base','both'),('tail','both'),('extend','both')]
COUNTS=[32,64,65,255,256,257,512,1025,4096,9001,17001,32768]
N=160
KEY='08-short'

def cases():
    for n in COUNTS:
        yield str(n),'ABC',28367241,n
    yield 'long-ranks','ABCD',136521745133,512
    yield 'close','REDY',512,512
    yield 'unicode','αβγδε',821973,512

def tests():
    for label,code,start,n in cases():
        inp=f'{code}\n{start}\n{n}\n'.encode()
        answer=''.join(boundaries.oracle(code,i) for i in range(start,start+n))
        yield label,(inp,(answer+'\n'+code+'\n').encode())

def schedule(work):
    rng=random.Random(5860981)
    for r in range(-4,N,2):
        for label in rng.sample(list(work),len(work)):
            order=rng.sample(ARMS,len(ARMS))
            for off in range(2):
                for pos,arm in enumerate(order[::1-2*off]):
                    yield r+off,pos,label,arm

def check(root):
    ids=read(root/'ids.json')
    for arm in ARMS:
        exe=root/arm/KEY/'solver'
        require(ids[arm]['solver']==pt.file_digest(exe),'solver')
        for tag,inp,rc,out,err in boundaries.stream():
            p=sp.run([exe],input=inp.encode(),capture_output=True,timeout=8)
            require((rc,out.encode(),err.encode())==(p.returncode,p.stdout,p.stderr),'bad boundary control')
            print(arm,ids[arm]['solver'],*boundaries.identity(tag,inp,rc,out,err),sep=',')
        require(ids[arm]['solver']==pt.file_digest(exe),'solver changed')

def run(root):
    images=read(root/'ids.json')
    work=dict(tests())
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(FIELDS)
    for r,pos,label,arm in schedule(work):
        wd=root/'traces'/arm/'base'/KEY
        data,result=work[label]
        refs=images[arm]
        trace=wd/'trace'
        require(pt.file_digest(trace)==refs['trace'],'bad probe')
        start=time.perf_counter_ns()
        p=sp.run(['./trace'],cwd=wd,input=data,capture_output=True,
                 env={'LC_ALL':'C','PATH':'/usr/bin:/bin','TMPDIR':'.','HOME':'.'},timeout=10)
        end=time.perf_counter_ns()
        require(p.returncode==0 and p.stdout==result and len(p.stderr)==112 and pt.file_digest(trace)==refs['trace'],'wrong result')
        writer.writerow([r,pos,label,arm,refs['solver'],refs['trace'],pt.digest(data),pt.digest(result),
                         start,end,*struct.unpack('<14Q',p.stderr)])

def report(root):
    images=read(root/'ids.json')
    require(list(images)==ARMS,'unexpected program roster')
    require(len({x['solver'] for x in images.values()})==len(ARMS),'duplicate program')
    require(len({x['trace'] for x in images.values()})==len(ARMS),'duplicate probe')
    require(len({x['app/program.o'] for x in images.values()})==1,'changed application')
    sizes=list(boundaries.stream())
    require(len(sizes)==331,'boundary schedule')
    with (root/'checks.csv').open() as f:
        rows=csv.reader(f)
        for arm in ARMS:
            for case in sizes:
                require(next(rows)==[arm,images[arm]['solver'],*boundaries.identity(*case)],'wrong check')
        require(next(rows,None) is None,'extra check')
    work=dict(tests())
    values={}
    with (root/'raw.csv').open() as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames==FIELDS,'schema')
        for (r,pos,label,arm),row in zip(schedule(work),reader,strict=True):
            require((int(row['round']),int(row['position']),row['dataset'],row['arm'])==(r,pos,label,arm),'schedule')
            require(row['exe']==images[arm]['solver'] and row['probe']==images[arm]['trace'] and
                    row['input']==pt.digest(work[label][0]) and row['output']==pt.digest(work[label][1]),'binding')
            t={k:int(row[k]) for k in STAMPS+['start','end']}
            require(t['start']<=t['birth']<=t['entry']<=t['first_start']<=t['first_done']<=t['last_input']<=t['eof']
                <t['before_output']<=t['written']<=t['leave']<=t['end'] and t['writes']>0 and t['reads']>0 and t['bytes']==len(work[label][0]),'timestamps')
            if r>=0:values[label,arm,r]=t['before_output']-t['eof']
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('case base arm base_ns arm_ns delta_ns lower ratio upper'.split())
    for label in work:
        for base,arm in PAIRS:
            a=[values[label,base,r] for r in range(N)]
            b=[values[label,arm,r] for r in range(N)]
            writer.writerow([label,base,arm,median(a),median(b),median(y-x for x,y in zip(a,b)),*interval([y/x for x,y in zip(a,b)],len(work)*len(PAIRS))])
if __name__=='__main__':
    if not __debug__: raise RuntimeError("assertions required")
    if Path(sys.argv[2]).name in ('append','next'):extend()
    {'check':check,'run':run,'report':report}[sys.argv[1]](Path(sys.argv[2]).resolve())
