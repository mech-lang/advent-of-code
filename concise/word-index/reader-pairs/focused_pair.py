"""Focused development comparison. Reuse the audited collector and the two retained C programs."""
import csv, gzip, json, os, re, secrets, shutil, subprocess as sp, sys, time
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import median
import paired
from paired import inputs, pt, read, require
from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR
from field_study import policy, write
from focus_study import script

HERE = Path(__file__).resolve().parent
Q = Path(paired.__file__).resolve().parents[1]
sys.path.insert(0, str(Q/'reserve-log'))
from reserve import reserve_empty
OLD = Q/'bounds/builds.json'
require(pt.file_digest(OLD) == '69c016e03f54dd99ad4df8978ecb0aba77308c00a9d951e61ddfb52a0bebf362', 'different release')
REF = baseline(ROOT_DIR)
PEERS = {1:'p01', 8:'p24'}
KEYS = {f'{d:02}-short' for d in PEERS}
WORK = inputs()
N, W, VISITS, FAMILY = 256, 4, 8, 352
LENGTH = 16 * (N+W)
TEXT = script(1)
CODE = TEXT[:TEXT.index(b'def schedule(')] + (HERE/'pair_order.py').read_bytes() + TEXT[TEXT.index(b'\ndef record('):]
NS = {}
exec(CODE, NS)
PREFLIGHT = ROOT_DIR.parent/'field_preflight.py'
require(pt.file_digest(PREFLIGHT) == 'da9787641d9e15cb134d82ceb58b7a40c48c1cec0e12f95a6c139233af5a9798', 'preflight changed')
AUX = {'protocol.py':CODE, 'preflight.py':PREFLIGHT.read_bytes().replace(b'== 34',b'== 8')}
TOOLS = {**REF['tools'], **{k:pt.digest(v) for k,v in AUX.items()}}
BUSY = re.compile(r'paired|solver|clang(-[0-9]+)?|rustc|cargo|ld|cc|swiftc|ninja|lto|clang\+\+|nim|ar|build-script-build')

def builds():
    meta = read(HERE/'images.json')
    require(set(meta) == {'before','after'} and all(set(b)==KEYS for b in meta.values()), 'missing images')
    for key,a in meta['before'].items():
        b=meta['after'][key]
        require(a == read(OLD)['cases'][key] and a['object_sha256']==a['obj'], 'wrong stock image')
        require(b == dict(a,exe=b['exe'],prebuilt_host_sha256=b['prebuilt_host_sha256'])
                and a['exe']!=b['exe'] and a['prebuilt_host_sha256']!=b['prebuilt_host_sha256'], 'application or host')
    require(meta["after"]==read(HERE/"screen-3/images.json")["boundary"], "different candidate")
    return meta

def plans(uid):
    imgs = builds()
    rng = Random(2026122018)
    require(re.fullmatch('[0-9a-f]{32}',uid), 'run id')
    for j in range(VISITS):
        for label in rng.sample(list(WORK),4):
            cases={}
            for day, peer in PEERS.items():
                key = f'{day:02}-short'
                work = WORK[label]
                for letter, arm in [('a','before'),('b','after')]:
                    for role, old in [('m',key),('c',peer)]:
                        code=f'{day:02}-{letter}-{role}'
                        case = dict(REF['cases'][old], key=code, **work[old])
                        if role=='m':
                            build=imgs[arm][key]
                            require(case['source']==build['source'] and case['profile']==build['profile'], 'changed source')
                            case.update(build=build,exe=build['exe'])
                        require(case['day']==day and case['input']==work[key]['input'],'workload')
                        cases[code]=case
            yield f'{j}-{label}',dict(REF,run_id=uid,seed=rng.getrandbits(63),tools=TOOLS,study='development',
                compiler=None,checks=None,dataset=label,cases=cases,rounds=N,warmups=W)

def freeze(root):
    root.mkdir(parents=True,exist_ok=True)
    uid=secrets.token_hex(16)
    write(root/'pins.json', dict(uid=uid,visits={v:pt.seal(p) for v,p in plans(uid)}))

def timeline(root):
    pins=read(root/'pins.json')
    visits=list(plans(pins['uid']))
    require(list(pins['visits'].items())==[(v,pt.seal(p)) for v,p in visits], 'visit seal or order')
    return visits

def stage(images,tools,private,work,archive):
    require(work.is_relative_to('/private/tmp') and not work.exists(), 'use new private scratch')
    work.mkdir(mode=0o700)
    policy(work)
    for visit,p in timeline(archive):
        root=work/visit
        (root/'input').mkdir(parents=True)
        (root/'answers').mkdir()
        src=private/'daily'/p['dataset']
        for key,case in p['cases'].items():
            folder=root/key
            d=case['day']
            if case['lang']=='Mech':
                original=f'{d:02}-short'
                image=images/('before' if key[3]=='a' else 'after')/original
                require(pt.file_digest(image/'app/program.o')==case['build']['obj'] and
                        pt.file_digest(image/'host.o')==case['build']['prebuilt_host_sha256'],'object changed')
                folder.mkdir()
                shutil.copyfile(image/'solver',folder/'solver')
                shutil.copyfile(src/'input'/str(d),root/'input'/str(d))
            else:
                original=PEERS[d]
                shutil.copytree(tools/original,folder,symlinks=True)
            exe=folder/'solver'
            require(not exe.is_symlink() and pt.file_digest(exe)==case['exe'],'wrong image')
            exe.chmod(0o555)
            shutil.copyfile(src/'answers'/original,root/'answers'/key)
            require(pt.file_digest(root/'input'/str(d))==case['input'] and
                    pt.file_digest(root/'answers'/key)==case['stdout'],'substituted work')
        for k,h in p['tools'].items():
            (root/k).write_bytes(AUX[k] if k in AUX else (tools/k).read_bytes())
            require(pt.file_digest(root/k)==h,'tool changed')
        write(root/'plan.json',p)

def active():
    return sorted(name for path in sp.check_output(['/bin/ps','-A','-o','comm='],text=True).splitlines()
                  if BUSY.fullmatch(name:=Path(path.strip()).name))

def run(work,root):
    visits=timeline(root)
    require(shutil.disk_usage(work).free > 512*1024**2, 'low disk')
    with (root/'preflight.ndjson').open('xb') as pf, (work/'times').open('xb') as raw:
        allocated=reserve_empty(raw,384*len(visits)*LENGTH)
        print('reserved',allocated,'bytes',flush=True)
        for phase,f in [('preflight',pf),('collect',raw)]:
            for name,p in visits:
                if f is pf and not name.startswith('0-'):continue
                wd=work/name
                require(read(wd/'plan.json')==p,'changed plan')
                while busy:=active():
                    print(time.time_ns(),name,'waiting',busy,flush=True)
                    time.sleep(3)
                print(time.time_ns(),phase,name,'start',flush=True)
                sp.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',phase+'.py',pt.seal(p)],
                       cwd=wd,stdout=f,check=True)
                print(time.time_ns(),phase,name,'end',active(),flush=True)
    with (work/'times').open('rb') as s,(root/'samples.ndjson.gz').open('xb') as dest:
        with gzip.GzipFile(filename='',mode='wb',fileobj=dest,mtime=0,compresslevel=6) as z:
            shutil.copyfileobj(s,z)

def samples(root):
    visits=timeline(root)
    expected=[dict(key=k,window=w,case=pt.seal(c),plan=pt.seal(p),output=c['stdout'],ok=True)
              for name,p in visits[:4] for k,c in sorted(p['cases'].items()) for w in pt.WINDOWS]
    require(len(expected)==64 and [json.loads(r) for r in (root/'preflight.ndjson').read_bytes().splitlines()]==expected,
            'preflight')
    result=defaultdict(list)
    with gzip.open(root/'samples.ndjson.gz','rb') as f:
        for _,p in visits:
            order=defaultdict(list)
            bins=NS['verify_samples'](p,events(f,LENGTH,order),pt.seal(p))
            for day in PEERS:
                codes=[f'{day:02}-{k}' for k in ['a-m','a-c','b-m','b-c']]
                for w in pt.WINDOWS:
                    slots=list(zip(*(order[k,w] for k in codes),strict=True))
                    times=list(zip(*(bins[k,w] for k in codes),strict=True))
                    require(len(slots)==len(times)==N,'cell count')
                    for i in range(0,N,4):
                        require({s[0] for s in slots[i:i+4]}==set(range(4)), 'unbalanced visits')
                    for (a,c,b,e),data in zip(slots,times,strict=True):
                        require(c==a^1 and b==a^2 and e==b^1,'unmatched order')
                        result[day,p['dataset'],w,'Mech first' if a<c else 'C first'].append(data)
        require(not f.read(1) and len(result)==32,'trailing or incomplete data')
    return result

def score(x,y):
    ratios=[a/b for a,b in zip(x,y,strict=True)]
    require(len(ratios)==1024 and min(ratios)>0,'bad comparison')
    direct=interval(ratios,FAMILY)
    grouped=interval([median(ratios[i:i+32]) for i in range(0,len(ratios),32)],FAMILY)
    verdict='faster' if max(direct[2],grouped[2])<1 else 'slower' if min(direct[0],grouped[0])>1 else 'open'
    return [median(x)/1e3,median(y)/1e3,median(a-b for a,b in zip(x,y,strict=True))/1e3,*direct,*grouped,verdict]

def report(root):
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('day dataset window order comparison x_us y_us delta_us lower ratio upper grouped_lower grouped_ratio grouped_upper decision'.split())
    data=samples(root)
    for day in PEERS:
        for label in WORK:
            for window in pt.WINDOWS:
                for order in ('Mech first','C first'):
                    row=day,label,window,order
                    a,c,b,e=zip(*data[row],strict=True)
                    for label2,x,y in [('before/C',a,c),('after/C',b,e),('after/before',b,a),('C-repeat',e,c)]:
                        writer.writerow([*row,label2,*score(x,y)])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    dict(freeze=freeze,stage=stage,run=run,report=report)[sys.argv[1]](*(Path(p).resolve() for p in sys.argv[2:]))
