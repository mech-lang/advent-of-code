"""One new eight-panel study. Preserve the interrupted study and its analysis."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'precision'
STORAGE = HERE.parent/'reserve-log'
sys.path[:0] = [str(OLD),str(STORAGE)]
import precision
import reserve
from precision import PANELS, prior, pt, replay, require, sealed, panel_set
from independent import read_panel

PARENT_PLAN = '96034ab488f5a3e49820bcc3866238deae4ad34f253104f28d831285c69c1799'
BUSY = re.compile(r'paired|clang(-[0-9]+)?|rustc|cargo|ld|cc|swiftc|ninja|lto|clang\+\+|nim|ar|build-script-build')
HEADROOM = 720 * 1024**2


def seed(panel, name):
    require(panel in PANELS, 'panel name')
    key = f'm1-advent-allocated-v1/{PARENT_PLAN}/{panel}/{name}'
    return int.from_bytes(hashlib.sha256(key.encode('ascii')).digest()[:8], 'big')


def configure():
    for file, sha in [(OLD/'PLAN.sha256',PARENT_PLAN),
                      (OLD/'precision.py','6616c2ba4318e69a9d6c8114ff4fd60eed16006f31d3dd6014d1a84ba7a7fefc'),
                      (STORAGE/'reserve.py','7c02c6ef57a65985d7c5daf4d461117300306dc90e9bccccb3a9505b4308f0cd')]:
        require(pt.file_digest(file)==sha,'changed reference')
    for row in (OLD/'PLAN.sha256').read_text().splitlines():
        digest, rel = row.split('  ',1)
        require(pt.file_digest(OLD/rel)==digest,'changed prior plan')
    precision.configure()
    earlier = set(precision.panel_set(OLD))
    reference = replay.plans
    labels = prior.read(OLD/'p01/results/schedule.json')
    old_seeds = {precision.seed(p,k) for p in PANELS for k in labels}
    new_seeds = {seed(p,k) for p in PANELS for k in labels}
    require(len(new_seeds)==256 and not old_seeds.intersection(new_seeds),'seed reuse')
    def plans(folder):
        panel = folder.parent.name
        for label, plan in reference(folder):
            require(plan['run_id'] not in earlier, 'prior attempt identifier')
            require(label in labels and plan['seed']==precision.seed(panel,label),
                    'changed visit')
            yield label, dict(plan,seed=seed(panel,label))
    replay.plans = plans


def workers():
    names=subprocess.check_output(['/bin/ps','-A','-o','comm='],text=True)
    return dict(sorted(Counter(v for path in names.splitlines()
                                if BUSY.fullmatch(v:=Path(path.strip()).name)).items()))


def log(action, **fields):
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    print(json.dumps(dict(time=stamp,action=action,**fields),separators=(',',':')), flush=True)


def quiet(target, initial=False, before_reservation=False):
    """Only wait at a visit boundary. Any observed overlap stays in the sample."""
    required=7 if initial else 1
    waiting=0
    polls=0
    previous=None
    while True:
        live=workers()
        polls+=1
        available=shutil.disk_usage(target).free
        low=before_reservation and available<HEADROOM
        if live or low:
            required=7
            waiting=0
            if (live,low)!=previous or polls%60==0:
                log('waiting',workers=live,low_disk=low,free_bytes=available,polls=polls)
        else:
            waiting+=1
            if waiting>=required:
                log('ready',polls=polls,quiet=waiting,free_bytes=available)
                return
        previous=(live,low)
        time.sleep(10)


def write(work, visits, handles):
    # The sandbox, arguments, case directory and inherited stdout are the same as reserve.write_visits.
    for phase,tool in [('preflight','preflight.py'),('samples','collect.py')]:
        for label,plan in visits:
            if phase=='preflight' and plan['block']:
                continue
            quiet(work)
            log('start',phase=phase,visit=label)
            subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',tool,pt.seal(plan)],
                           check=True,cwd=work/'private'/label,stdout=handles[phase])
            log('end',phase=phase,visit=label,workers=workers())


def collect(work,visits):
    out=work/'results'
    sizes,n=reserve.capacity(pt,visits)
    require(n==565760,'incomplete panel')
    quiet(work,initial=True,before_reservation=True)
    raw=out/'samples.ndjson'
    packed=out/'samples.ndjson.gz'
    with reserve.streams(out,sizes) as handles, packed.open('xb',buffering=0) as target:
        # Reserve room even for effectively incompressible input and gzip framing.
        capacity=sizes['samples']+sizes['samples']//50+65536
        reserve.reserve_empty(target,capacity)
        log('reservation',records=n,request=dict(sizes,archive=capacity),
            allocated={k:os.fstat(f.fileno()).st_blocks*512 for k,f in dict(handles,archive=target).items()})
        write(work,visits,handles)
        require(all(0<f.tell()<=sizes[k] for k,f in handles.items()),'wrong log extent')
        os.fsync(handles['samples'].fileno())
        with raw.open('rb') as src,gzip.GzipFile(filename='',fileobj=target,mode='wb',
                                                compresslevel=4,mtime=0) as dest:
            shutil.copyfileobj(src,dest)
        os.fsync(target.fileno())
        require(0<target.tell()<=capacity,'wrong archive extent')
    precision.same_bytes(raw,packed)
    replay.report(out, True)
    log('verified',raw_bytes=raw.stat().st_size,raw_sha256=pt.file_digest(raw),
        gzip_bytes=packed.stat().st_size,gzip_sha256=pt.file_digest(packed))
    raw.unlink()  # redundant temporary copy only after full report and byte comparison


def run(root,archive,name):
    require(root.is_relative_to('/private/tmp') and root!=archive, 'private work directory')
    sealed(root,archive)
    for other in PANELS:
        out=root/other/'results'
        if other<name:
            require((out/'by-order.csv').is_file() and (out/'samples.ndjson.gz').is_file()
                    and not (out/'samples.ndjson').exists(),'unfinished prior panel')
        else:
            require({f.name for f in out.iterdir()}==set(precision.PINS),'unexpected or repeated collection')
    work=root/name
    visits=replay.schedule(work/'results')
    collect(work,visits)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=('stage','pins','run','report','check'))
    p.add_argument('work',type=lambda v:Path(v).resolve())
    p.add_argument('--panel',choices=PANELS)
    p.add_argument('--archive',type=lambda v:Path(v).resolve(),default=HERE)
    for k in ('build','trial','private'):
        p.add_argument('--'+k,type=lambda v:Path(v).resolve())
    args=p.parse_args()
    configure()
    if args.task=='stage':
        precision.stage(args)
    elif args.task=='pins':
        sealed(args.work,args.archive)
    elif args.task=='run':
        require(args.panel in PANELS,'panel required')
        run(args.work,args.archive,args.panel)
    else:
        precision.report(args.work,args.task=='report')


if __name__=='__main__':
    main()
