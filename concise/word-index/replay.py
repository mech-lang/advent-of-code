"""Validate fresh M1 runs against the original visits. Keep every non-index build pinned."""
import argparse, gzip, hashlib, json, os, secrets, shutil, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'host-replay'))
import daily_panel as prior
from balanced_report import csv_bytes, estimates, events, interval
from balanced_study import pt, ROOT_DIR
from field_study import policy, write
from evidence import check_replay
from launch_report import check_preflight
from focus_study import script
from window_study import GROUP_WINDOWS

BUILD = '97563b4233cf4c50c44e286ba852d7534cd7a2c18d7e9bdb879ed574f612562c'
REVISION = 'd6e66f7ba19a06e3a1c164b174c0d6ede42dd173'
M, C = '01-short','p01'
ARMS = ('candidate','previous','mech-self','c-self','ab')
MODES = ('mixed','grouped')

def confirm(directory):
    pt.require(pt.file_digest(directory/'builds.json') == BUILD, 'candidate changed')
    meta=prior.read(directory/'builds.json')
    check_replay(directory,meta)
    old=prior.read(prior.HERE/'builds.json')['cases']
    revised=meta['cases']
    pt.require(set(old)==set(revised) and len(old)==12, 'wrong inventory')
    for k,item in revised.items():
        if k!=M:
            pt.require(item==old[k], 'another executable changed')
        else:
            signature = ('obj','object_sha256','exe')
            pt.require(item['obj']==item['object_sha256']!=old[k]['obj'] and
                       dict(item,**{f:old[k][f] for f in signature})==old[k],
                       'changed solver, host, flags, or configuration')
    return meta

def protocol(mode):
    pt.require(mode in MODES,'unknown schedule')
    return script(1)+(GROUP_WINDOWS if mode=='grouped' else b'')

def plans(out):
    meta=confirm(out)
    study=prior.read(out/'id.json')
    nonce,panel=study['run'],study['panel']
    pt.require(len(nonce)==32 and bytes.fromhex(nonce).hex()==nonce,'invalid run id')
    pt.require(panel in ('daily','pairs'),'unknown panel')
    archived=list(prior.visits(prior.HERE))
    for label,p in archived:
        pt.require(p['run_id']!=nonce,'reused ID')
        new=dict(p['cases'][M],exe=meta['cases'][M]['exe'],build=meta['cases'][M])
        common=dict(p,revision=REVISION,run_id=nonce,compiler=meta['compiler'],checks=meta['checks'])
        if panel=='daily':
            yield label,dict(common,cases=dict(p['cases'],**{M:new}))
            continue
        # Same order, input and timing seed within each window, paired with
        # the two controls and the direct before/after measurement.
        from random import Random
        visits=[(mode,arm) for mode in MODES for arm in ARMS]
        Random(p['seed'] ^ 20261219).shuffle(visits)
        for mode,arm in visits:
            old,peer=p['cases'][M],p['cases'][C]
            left,right={'candidate':(new,peer),'previous':(old,peer),
                        'mech-self':(new,new),'c-self':(peer,peer),'ab':(new,old)}[arm]
            cases={}
            for k,item in ((M,left),(C,right)):
                cases[k]=dict(item,key=item['key']+'@'+k,source_slot=M if item['lang']=='Mech' else C,
                             variant='C' if item['lang']!='Mech' else 'new' if item==new else 'old')
            yield label+'-'+mode+'-'+arm,dict(common,study='launch-order',mode=mode,arm=arm,cases=cases,
                     previous_compiler=p['compiler'],previous_revision=p['revision'],previous_checks=p['checks'],
                     tools=dict(p['tools'],**{'protocol.py':pt.digest(protocol(mode))}))

def schedule(out,stage=False):
    trials=list(plans(out))
    sealed={name:pt.seal(p) for name,p in trials}
    expected=32 if prior.read(out/'id.json')['panel']=='daily' else 32*len(ARMS)*len(MODES)
    pt.require(len(trials)==len(sealed)==expected,'missing visit')
    if stage:write(out/'schedule.json',sealed)
    pt.require(list(sealed.items())==list(prior.read(out/'schedule.json').items()),'changed schedule')
    return trials

def stage(panel,work,build,old,trial,private):
    pt.require(work.is_relative_to('/private/tmp') and not work.exists(),'need private scratch')
    work.mkdir(mode=0o700)
    out,staging=work/'results',work/'private'
    out.mkdir()
    staging.mkdir()
    policy(staging)
    for f in ('builds.json','checks.txt'):shutil.copyfile(build/f,out/f)
    write(out/'id.json',dict(run=secrets.token_hex(16),panel=panel))
    images={}
    for name,p in schedule(out,True):
        folder=staging/name
        source=private/'daily'/p['dataset']
        for f in ('input','answers'):(folder/f).mkdir(parents=True)
        for k,c in p['cases'].items():
            src=c.get('source_slot',k)
            day=str(c['day'])
            for path,target,field in [('input/'+day,'input/'+day,'input'),('answers/'+src,'answers/'+k,'stdout')]:
                shutil.copyfile(source/path,folder/target)
                pt.require(pt.file_digest(folder/target)==c[field],'changed input or answer')
            image=folder/k
            if (k,c['exe']) in images:
                shutil.copytree(images[k,c['exe']],image,copy_function=os.link,symlinks=True)
            elif c['lang']=='Mech':
                image.mkdir()
                srcdir=old if c.get('variant')=='old' else build
                shutil.copy(srcdir/src/'solver',image/'solver')
            else:
                shutil.copytree(trial/src,image,symlinks=True)
            images.setdefault((k,c['exe']),image)
            pt.require(pt.file_digest(image/'solver')==c['exe'],'different executable')
        for f,h in p['tools'].items():
            code=protocol(p['mode']) if panel=='pairs' and f=='protocol.py' else (trial/f).read_bytes()
            pt.require(pt.digest(code)==h,'different collector')
            (folder/f).write_bytes(code)
        if not p['block']:
            raw=(ROOT_DIR.parent/'field_preflight.py').read_bytes()
            pt.require(raw.count(b'== 34')==1,'wrong preflight')
            (folder/'preflight.py').write_bytes(raw.replace(b'== 34',f"== {len(p['cases'])}".encode()))
        write(folder/'plan.json',p)

def collect(work):
    out=work/'results'
    visits=schedule(out)
    for phase,tool in [('preflight','preflight.py'),('samples','collect.py')]:
        with (out/(phase+'.ndjson')).open('xb') as f:
            for label,p in visits:
                if phase=='preflight' and p['block']: continue
                print(phase,label,flush=True)
                subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',tool,pt.seal(p)],
                               check=True,cwd=work/'private'/label,stdout=f)
    with (out/'samples.ndjson').open('rb') as src, gzip.open(out/'samples.ndjson.gz','xb',compresslevel=4) as dest:
        shutil.copyfileobj(src,dest)
    report(out,True)

def observations(out):
    counts=0
    samples=defaultdict(lambda:([],[],[]))
    visit_rows=[]
    verifiers={}
    for mode in MODES:
        ns={}
        exec(protocol(mode),ns)
        verifiers[mode]=ns['verify_samples']
    full=prior.read(out/'id.json')['panel']=='daily'
    with gzip.open(out/'samples.ndjson.gz','rb') as raw, (out/'preflight.ndjson').open('rb') as pre:
        for name,p in schedule(out):
            pin=pt.seal(p)
            if not p['block']:check_preflight(pre,p,pin)
            n=(p['rounds']+p['warmups'])*len(p['cases'])*len(pt.WINDOWS)
            counts+=n
            order=defaultdict(list)
            verify=pt.verify_samples if full else verifiers[p['mode']]
            data=verify(p,events(raw,n,order),pin)
            for k,c in p['cases'].items():
                if (c['lang']=='Mech' if full else k==M):continue
                d=c['day']
                key=f'{d:02}-short'
                for w in pt.WINDOWS:
                    first=[x<y for x,y in zip(order[key,w],order[k,w],strict=True)]
                    triple=data[key,w],data[k,w],first
                    stats,_=estimates(*triple)
                    peer=c['key'] if full else p['mode']+'/'+p['arm']
                    visit_rows.append(dict(visit=name,dataset=p['dataset'],day=d,window=w,peer=peer,**stats))
                    for a,b in zip(samples[p['dataset'],d,w,peer],triple,strict=True):a.extend(b)
        pt.require(not raw.read(1) and not pre.read(1),'extra evidence')
    expected=(565760,176,1408) if full else (332800,80,640)
    pt.require((counts,len(samples),len(visit_rows))==expected,'wrong number of measurements')
    print('verified',counts,'processes')
    return samples,visit_rows

def paired(samples,visits):
    rows=[]
    for (dataset,day,window,peer),(a,b,first) in sorted(samples.items()):
        mode,arm=peer.split('/')
        for earlier in [True,False]:
            pairs=[(x,y) for x,y,left in zip(a,b,first,strict=True) if left==earlier]
            pt.require(len(pairs)==1024,'wrong order balance')
            ratios=[x/y for x,y in pairs]
            groups=[median(ratios[j:j+32]) for j in range(0,len(ratios),32)]
            low,med,high=interval(ratios,160)
            gl,gm,gh=interval(groups,160)
            if arm.endswith('-self'):
                verdict='inside' if min(low,gl)>1/1.005 and max(high,gh)<1.005 else (
                        'outside' if min(low,gl)>1.005 or max(high,gh)<1/1.005 else 'open')
            else:
                verdict='win' if max(high,gh)<1 else 'loss' if min(low,gl)>1 else 'open'
            rows.append(dict(dataset=dataset,window=window,mode=mode,arm=arm,left_first=earlier,
                             left_ns=median(x for x,y in pairs),right_ns=median(y for x,y in pairs),
                             difference_ns=median(x-y for x,y in pairs),low=low,paired=med,high=high,
                             group_low=gl,group_paired=gm,group_high=gh,outcome=verdict))
    pt.require(len(rows)==160,'comparison inventory')
    return {'by-visit.csv':visits,'pairs.csv':rows}

def report(out,save=False):
    full=prior.read(out/'id.json')['panel']=='daily'
    tables=(prior.results if full else paired)(*observations(out))
    for file,rows in tables.items():
        content=csv_bytes(rows)
        if save:
            with (out/file).open('xb') as stream:stream.write(content)
        pt.require(content==(out/file).read_bytes(),'changed results '+file)
    if full:
        for metric in ('balanced','daily','both_orders','both_grouped'):
            print(metric,Counter(r[metric] for r in tables['by-window.csv']))
        for r in tables['by-order.csv']:
            if r['peer']=='01/ednl/c':
                print(r['dataset'],r['window'],r['order'],round(r['median'],5),r['outcome'],r['group_outcome'])
    else:
        for mode in MODES:
            for arm in ARMS:
                for w in pt.WINDOWS:
                    print(mode,arm,w,Counter(r['outcome'] for r in tables['pairs.csv']
                        if (r['mode'],r['arm'],r['window'])==(mode,arm,w)))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['daily','pairs','run','check'])
    parser.add_argument('folder',type=Path)
    for flag in ('build','old','trial','private'):
        parser.add_argument('--'+flag,type=Path)
    args=parser.parse_args()
    folder=args.folder.resolve()
    if args.action=='check':report(folder)
    elif args.action=='run':
        pt.require(folder.is_relative_to('/private/tmp'),'private scratch required')
        collect(folder)
    else:
        stage(args.action,folder,args.build,args.old,args.trial,args.private)
