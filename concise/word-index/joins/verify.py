"""Recompute all release comparisons from bound schedules, oracles and observations."""
from contextlib import redirect_stdout
import csv
import io
from pathlib import Path
import random
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
for directory in ['cuts','stages']:
    sys.path.append(str(HERE.parent/directory))
from paired import checks,compare,inputs,interval,inventory,pt,read,require
import boundaries,transfer

def programs(root, rejected=False):
    controls=read(root/'builds.json')
    require(list(controls)==[f'{a}/{f}' for a in boundaries.ARMS for f in boundaries.FORMS], 'missing compiler')
    for name,info in controls.items():
        arm,form=name.split('/')
        compiled=read((root.parent if arm=='owned' else HERE.parent/'first')/'builds.json')
        require(compiled['compiler']==info['compiler'] and
                pt.file_digest(HERE.parent/'cuts'/(form+'.mec'))==info['source'] and
                info['host']==compiled['cases']['08-short']['prebuilt_host_sha256'],'transfer identity')
        if arm=='prior':
            table=list(csv.DictReader((HERE.parent/'cuts'/(form+'.csv')).read_text().splitlines()))
            require(table[0]['placement']=='stock' and info['obj']==table[0]['object']
                    and info['exe']==table[0]['executable'],'stock identity')
    for field in ['exe','obj']:
        require(controls['owned/direct'][field]==controls['owned/tiers'][field]
                and controls['prior/direct'][field]!=controls['prior/tiers'][field],'alias control')
    tests=list(boundaries.stream())
    require(len(tests)==331,'wrong oracle count')
    observed=[]
    with (root/'cases.csv').open() as f:
        rows=csv.reader(f)
        require(next(rows)=='variant image case payload code stdout stderr'.split(),'controls header')
        for name,info in controls.items():
            for case in tests:
                row=next(rows)
                if row==[name,info['exe'],*boundaries.identity(*case)]:
                    continue
                tag,payload,rc,out,err=case
                # Record the old diagnostic exactly. A mismatch in the
                # corrected build cannot use this historical failure path.
                require(name=='prior/tiers' or (rejected and name.startswith('owned/')),
                        'unexpected result in candidate')
                require(tag=='index' and payload in {f'ABC\n0\n{n}\n' for n in (4,5,61,64)},
                        'unexpected historical failure')
                actual=[1,'','missing thin text buffer\n']
                require(row==[name,info['exe'],*boundaries.identity(tag,payload,*actual)],
                        'different diagnostic')
                observed.append(dict(variant=name,case=tag,input=payload,expected=[rc,out,err],actual=actual))
        require(next(rows,None) is None,'extra control')
    require(len(observed)==(12 if rejected else 4) and observed==read(root/'errors.json'),
            'historical mismatch ledger')
    if rejected:
        partial=(root/'partial.csv').read_bytes()
        require(len(partial.splitlines())==595 and (root/'cases.csv').read_bytes().startswith(partial),
                'incomplete first attempt was changed')

def profiles():
    transfer.use_screen()
    for panel in ['screen','release']:
        root=HERE/panel
        if panel=='release':
            transfer.use_release()
        images=read(root/'ids.json')
        require(list(images)==list(transfer.SOURCES),'profile roster')
        for arm,item in images.items():
            trial=HERE if arm=='owned' else HERE.parent/'first'
            host=read(trial/'builds.json')['cases']['08-short']['prebuilt_host_sha256']
            require(item['host.o']==host,'wrong profile host')
        result=io.StringIO()
        with redirect_stdout(result):
            transfer.report(root)
        require(result.getvalue()==(root/'profile-summary.csv').read_text(),'bad probe totals')

def layouts(base):
    rng=random.Random(10490198)
    work=inputs()['original']
    images=read(HERE/'layout/images.json')
    arms=['base','entry','imports','runtime']
    keys=sorted(images)
    require(keys==[f'{n:02}-short' for n in [1,2,3,4,8,11]],'layout roster')
    points={(k,a):[] for k in keys for a in arms}
    with (HERE/'layout/times.csv').open() as f:
        it=csv.reader(f)
        require(next(it)=='day arm round index input answer image ns'.split(),'layout fields')
        for r in range(-4,256,2):
            rng.shuffle(keys)
            for k in keys:
                require(images[k]['base']==base[k]['exe'],'layout control')
                order=rng.sample(arms,len(arms))
                for n in [r,r+1]:
                    for pos,arm in enumerate(order):
                        row=next(it)
                        require(row[:-1]==[k,arm,str(n),str(pos),work[k]['input'],work[k]['stdout'],images[k][arm]] and int(row[-1])>0,'layout reading')
                        if n>=0: points[k,arm].append(int(row[-1]))
                    order.reverse()
        require(next(it,None) is None,'extra layout events')
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow('program arm delta_ns lower ratio upper'.split())
    for k in sorted(keys):
        for arm in arms[1:]:
            pairs=list(zip(points[k,'base'],points[k,arm],strict=True))
            w.writerow([k,arm,median(b-a for a,b in pairs),*interval([b/a for a,b in pairs],18)])
    return out.getvalue()

def verify():
    if not __debug__:raise RuntimeError('assertions required')
    base,current=inventory(HERE.parent/'first'),inventory(HERE)
    checks(HERE,current)
    key='08-short'
    prototype=inventory(HERE/'attempt')
    hosts=read(HERE/'hosts.json')
    require(set(hosts)=={'prior','candidate'},'host inventories')
    for panel,inventory_items in [('prior',base),('candidate',current)]:
        require(set(hosts[panel])=={b['prebuilt_host_sha256'] for b in inventory_items.values()},'host identity')
    for k,prior in base.items():
        candidate=current[k]
        trial=prototype[k]
        require(dict(prior,obj=trial['obj'],object_sha256=trial['obj'],exe=trial['exe'])==trial,
                'prototype changed source, configuration or host')
        require((prior['exe']!=trial['exe'])==(prior['obj']!=trial['obj'])==(k==key),'prototype scope')
        require((prior['exe']!=candidate['exe'])==(k==key),'changed linked image set')
        h=candidate['prebuilt_host_sha256']
        require(hosts['prior'][prior['prebuilt_host_sha256']]==hosts['candidate'][h],'host variant changed')
        require(dict(trial,prebuilt_host_sha256=h,exe=candidate['exe'])==candidate,
                'runtime correction changed application object, source or configuration')
    require(layouts(base)==(HERE/'layout/summary.csv').read_text(),'layout mismatch')
    programs(HERE/"attempt"/"controls",True)
    programs(HERE/"controls")
    profiles()
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('study,case,window,arm,base_us,candidate_us,paired_delta_us,lower,ratio,upper'.split(','))
    w.writerows(compare(HERE/'paired',8,{'base':base[key],'owned':current[key]}))

if __name__=='__main__':
    verify()
