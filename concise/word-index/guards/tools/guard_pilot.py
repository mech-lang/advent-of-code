"""Intermediate comparison with full compiler object checks. Keeps the pinned reader and stdin oracle checks."""
from pathlib import Path
import json,sys,subprocess,shutil,secrets
from random import Random
from collections import defaultdict
from statistics import median
from balanced_study import ROOT_DIR,pt
from balanced_inputs import baseline
from balanced_report import events,interval
from field_study import policy,write
from focus_study import script

def run(root,source,trial,inputs,day,arms):
    assert root.is_relative_to('/private/tmp')
    root.mkdir(mode=0o700)
    private=root/'private'
    private.mkdir(mode=0o700)
    policy(private)
    ref=baseline(ROOT_DIR)
    manifest=ROOT_DIR/'inputs.json'
    pt.require(pt.file_digest(manifest)=='3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861','fixture list')
    fixture=json.loads(manifest.read_bytes())['daily']
    nonce=secrets.token_hex(16)
    key=f'{day:02}-short'
    code=script(day)
    tools=dict(ref['tools'],**{'protocol.py':pt.digest(code)})
    plans={}
    rng=Random(72011593)
    for label in fixture:
        loc=private/label
        (loc/'answers').mkdir(parents=True)
        (loc/'input').mkdir()
        meta=fixture[label][key]
        src=inputs/'daily'/label
        shutil.copyfile(src/'input'/str(day),loc/'input'/str(day))
        for k,sha in tools.items():
            (loc/k).write_bytes(code if k=='protocol.py' else (trial/k).read_bytes())
            pt.require(pt.file_digest(loc/k)==sha,'tool')
        cases={}
        for name in arms:
            (loc/name).mkdir()
            image=source/name/key
            exe=loc/name/'solver'
            shutil.copy(image/'solver',exe)
            shutil.copyfile(src/'answers'/key,loc/'answers'/name)
            pt.require(name in ('base','checks','local','pool'),'unknown build')
            root_build = Path('guard' if name in ('checks','pool') else 'bytes')
            build = json.loads((root_build/'builds.json').read_bytes())['cases'][key]
            pt.require(pt.file_digest(image/'app/program.o')==build['obj']==build['object_sha256'],'object')
            if name in ('local','pool'):
                runtime=pt.file_digest(Path('inline/inline-pool-direct')/key/'host.o')
                pt.require(pt.file_digest(image/'host.o')==runtime,'host')
                build=dict(build,exe=pt.file_digest(image/'solver'),prebuilt_host_sha256=runtime)
            pt.require(pt.file_digest(exe)==build['exe'],'exe')
            cases[name]=dict(ref['cases'][key],key=name,exe=build['exe'],build=build,**meta)
        p=dict(ref,run_id=nonce,seed=rng.getrandbits(63),tools=tools,study='development',
               compiler=None,checks=None,dataset=label,cases=cases,rounds=1024)
        write(loc/'plan.json',p)
        plans[label]=p
    write(root/'pilot.json',plans)
    with (root/'samples.ndjson').open('xb') as out:
        for name,p in plans.items():
            subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B','collect.py',pt.seal(p)],cwd=private/name,stdout=out,check=True)
    ns={}
    exec(code,ns)
    with (root/'samples.ndjson').open('rb') as f:
        for label,p in plans.items():
            n=(p['rounds']+p['warmups'])*len(arms)*2
            bins=ns['verify_samples'](p,events(f,n,defaultdict(list)),pt.seal(p))
            for w in pt.WINDOWS:
                a=bins['base',w]
                print(label,w,round(median(a)/1000,1),end=' ')
                for arm in arms[1:]:
                    b=bins[arm,w]
                    print(arm,*(round(v,3) for v in interval([y/x for x,y in zip(a,b,strict=True)],len(plans)*2*(len(arms)-1))),end=' ')
                print()
        pt.require(not f.read(1),'extra events')
if __name__=='__main__':
    run(*[Path(p).resolve() for p in sys.argv[1:5]],int(sys.argv[5]),sys.argv[6:])
