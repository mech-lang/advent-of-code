"""Focused, order-balanced comparisons using the existing native M1 measurement protocol."""
from collections import Counter, defaultdict
from argparse import ArgumentParser
from pathlib import Path
from random import Random
from statistics import median
import json
import re
import secrets
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from balanced_inputs import baseline
from balanced_report import csv_bytes, estimates, events, interval
from balanced_study import ROOT_DIR, pt
from evidence import check_replay
from field_study import policy, write
from launch_report import check_preflight

# Each panel is separate. Reconstruct its inputs and output adapters from the frozen manifest.
TRIALS = {
    'schedule': ([12], 4, 64, 50778340, 'e7a33a7b7629dab32670621339d19597a1ddd274',
                 '8a90d76c08603c9a43a54179e854d7ac0bf29335b56bdeedaf11d73e5e84cc26'),
    'ascii': ([4], 4, 64, 50778339, 'c0bdb34916aa34cbf820e12b002f5fc086136f04',
              '7682d4ad2ba5163fec8d8500ede12cf6f8336b36eec6acf594676f5bc8ccf68f'),
}
CONTROL='1abf6c8d5f4be5b4bb89f640e50c0b9dcdba0d247aac970c145d31c0494089a5'
INPUTS='3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'

def protocol(study):
    src=(ROOT_DIR.parents[1]/'benchmarks/post-advent/qualification/protocol.py').read_bytes()
    pattern=b'set(groups) == set(range(1, 13))'
    pt.require(src.count(pattern)==1,'different schedule')
    return src.replace(pattern,f'set(groups) == {set(TRIALS[study][0])}'.encode())

def keys(d):
    return f'{d:02}-short',f'{d:02}-control'

def visits(study,out):
    days,blocks,rounds,seed,revision,build_sha=TRIALS[study]
    original=baseline(ROOT_DIR)
    meta={}
    for name,src,pin in [('before',ROOT_DIR.parent/'windows',CONTROL),('after',out,build_sha)]:
        pt.require(pt.file_digest(src/'builds.json')==pin,'changed compiler or build')
        meta[name]=json.loads((src/'builds.json').read_bytes())
        check_replay(src,meta[name])
    pt.require(pt.file_digest(ROOT_DIR/'inputs.json')==INPUTS,'fixture list changed')
    fixtures=json.loads((ROOT_DIR/'inputs.json').read_bytes())['daily']
    nonce=(out/'run_id').read_text().strip()
    pt.require(re.fullmatch('[0-9a-f]{32}',nonce),'invalid run id')
    settings=dict(original,study=study,revision=revision,run_id=nonce,rounds=rounds,
                  compiler=meta['after']['compiler'],checks=meta['after']['checks'],
                  control_compiler=meta['before']['compiler'],control_checks=meta['before']['checks'],
                  tools=dict(original['tools'], **{'protocol.py':pt.digest(protocol(study))}))
    rng=Random(seed)
    labels=sorted(fixtures)
    for block in range(blocks):
        rng.shuffle(labels)
        for label in labels:
            cases={k:dict(c,**fixtures[label][k]) for k,c in original['cases'].items() if c['day'] in days}
            for d in days:
                key,ref=keys(d)
                old,new=[v['cases'][key] for v in meta.values()]
                pt.require(dict(new,exe=old['exe'],prebuilt_host_sha256=old['prebuilt_host_sha256'])==old,
                           'changed program or code generation')
                cases[ref]=dict(cases[key],key=ref,exe=old['exe'],build=old)
                cases[key]=dict(cases[key],exe=new['exe'],build=new)
            yield f'{block:02}-{label}',dict(settings,block=block,dataset=label,seed=rng.getrandbits(63),cases=cases)

def stage(study,out,staging,build,before,trial,private):
    out.mkdir(mode=0o700)
    staging.mkdir(mode=0o700)
    policy(staging)
    for f in ('builds.json','checks.txt'):
        shutil.copyfile(build/f,out/f)
    (out/'run_id').write_text(secrets.token_hex(16)+'\n')
    schedule={}
    for name,p in visits(study,out):
        root=staging/name
        answers=private/'daily'/p['dataset']/'answers'
        (root/'answers').mkdir(parents=True)
        (root/'input').mkdir()
        for d in TRIALS[study][0]:
            shutil.copyfile(answers.parent/'input'/str(d),root/'input'/str(d))
        for k,c in p['cases'].items():
            key,control=keys(c['day'])
            expected=(answers/(key if k==control else k)).read_bytes()
            pt.require(pt.digest(expected)==c['stdout'] and pt.file_digest(root/'input'/str(c['day']))==c['input'],'fixture')
            (root/'answers'/k).write_bytes(expected)
            if k in (key,control):
                (root/k).mkdir()
                shutil.copy((build if k==key else before)/key/'solver',root/k/'solver')
            else:
                shutil.copytree(trial/k,root/k,symlinks=True)
            pt.require(pt.file_digest(root/k/'solver')==c['exe'],'image')
        for f,h in p['tools'].items():
            (root/f).write_bytes(protocol(study) if f=='protocol.py' else (trial/f).read_bytes())
            pt.require(pt.file_digest(root/f)==h,'collector')
        if not p['block']:
            raw=(ROOT_DIR.parent/'field_preflight.py').read_bytes()
            pt.require(raw.count(b'== 34')==1,'preflight')
            (root/'preflight.py').write_bytes(raw.replace(b'== 34',f"== {len(p['cases'])}".encode()))
        write(root/'plan.json',p)
        schedule[name]=pt.seal(p)
    write(out/'schedule.json',schedule)

def load(study,out):
    schedule=list(visits(study,out))
    pt.require([(k,pt.seal(p)) for k,p in schedule]==list(json.loads((out/'schedule.json').read_bytes()).items()),'plan')
    return schedule

def collect(study,out,staging):
    schedule=load(study,out)
    for phase,script in [('preflight','preflight.py'),('samples','collect.py')]:
        with (out/(phase+'.ndjson')).open('xb') as log:
            for name,p in schedule:
                if phase=='preflight' and p['block']:continue
                subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',script,pt.seal(p)],
                               cwd=staging/name,stdout=log,check=True)
        print(phase,flush=True)

def report(study,out,save=False):
    days,blocks,rounds,*_=TRIALS[study]
    ns={}
    exec(protocol(study),ns)
    samples=defaultdict(lambda:([],[],[]))
    total=0
    with (out/'preflight.ndjson').open('rb') as pre,(out/'samples.ndjson').open('rb') as raw:
        for name,p in load(study,out):
            pin=pt.seal(p)
            if not p['block']:check_preflight(pre,p,pin)
            n=(p['rounds']+p['warmups'])*len(p['cases'])*2
            total+=n
            order=defaultdict(list)
            data=ns['verify_samples'](p,events(raw,n,order),pin)
            for k,c in p['cases'].items():
                d=c['day']
                key,_=keys(d)
                if k==key:continue
                for w in pt.WINDOWS:
                    first=[x<y for x,y in zip(order[key,w],order[k,w],strict=True)]
                    v=data[key,w],data[k,w],first
                    estimates(*v)
                    for a,b in zip(samples[p['dataset'],d,w,c['key']],v,strict=True):a.extend(b)
        pt.require(not raw.read(1) and not pre.read(1),'extra records')
    outrows=[]
    for (label,d,w,peer),(a,b,first) in sorted(samples.items()):
        pt.require(len(a)==blocks*rounds,'missing rounds')
        stats,ratios=estimates(a,b,first)
        for subset,indices in [('all',list(range(len(a)))),('first',[i for i,f in enumerate(first) if f]),
                               ('second',[i for i,f in enumerate(first) if not f])]:
            vals=[ratios[i] for i in indices]
            lo,r,hi=interval(vals,max(len(samples)*3,352))
            outrows.append(dict(dataset=label,day=d,window=w,peer=peer,order=subset,pairs=len(vals),
                           mech_ns=median(a[i] for i in indices),peer_ns=median(b[i] for i in indices),
                           median=r,low=lo,high=hi,outcome='win' if hi<1 else 'loss' if lo>1 else 'open'))
    if save:
        with (out/'results.csv').open('xb') as f:f.write(csv_bytes(outrows))
    pt.require((out/'results.csv').read_bytes()==csv_bytes(outrows),'wrong summary')
    print(study,total,'events',Counter(r['outcome'] for r in outrows))

if __name__=='__main__':
    ap=ArgumentParser()
    ap.add_argument('study',choices=TRIALS)
    ap.add_argument('mode',choices=['stage','collect','check'])
    ap.add_argument('dir',type=Path)
    for opt in ('build','before','trial','private'):ap.add_argument('--'+opt,type=Path)
    ARGS=ap.parse_args()
    base=ARGS.dir.resolve()
    if ARGS.mode=='check':
        report(ARGS.study,base)
    else:
        pt.require(base.is_relative_to('/private/tmp'),'private scratch only')
        out,staging=base/'results',base/'private'
        if ARGS.mode=='stage':
            base.mkdir(mode=0o700)
            stage(ARGS.study,out,staging,ARGS.build,ARGS.before,ARGS.trial,ARGS.private)
        else:
            collect(ARGS.study,out,staging)
            report(ARGS.study,out,True)
