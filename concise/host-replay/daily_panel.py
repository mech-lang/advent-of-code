"""Rebuild the December 17 audit schedule and check every measurement of the updated images."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from gzip import open as gzopen
import json
import os
from pathlib import Path
import re
import secrets
import shutil
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from balanced_inputs import baseline
from balanced_report import compare, csv_bytes, estimates, events, interval
from balanced_study import ROOT_DIR, FIXTURES, pt, visit_plans
from evidence import check_replay
from field_study import policy, write
from launch_report import check_preflight

REVISION = 'e7a33a7b7629dab32670621339d19597a1ddd274'
BUILD = '8a90d76c08603c9a43a54179e854d7ac0bf29335b56bdeedaf11d73e5e84cc26'
OLD = '1abf6c8d5f4be5b4bb89f640e50c0b9dcdba0d247aac970c145d31c0494089a5'
PUBLISHED = 'ba9310769f58d7df644d18687cdbf9f46159492632e967920cee068d90a8bb5c'


def read(path):
    return json.loads(path.read_bytes())


def visits(folder, staging=False):
    base = baseline(ROOT_DIR)
    manifest = read(ROOT_DIR/'inputs.json')
    pt.require(pt.seal(manifest)==FIXTURES, 'changed fixtures')
    pt.require(pt.file_digest(folder/'builds.json')==BUILD, 'wrong compiler or build')
    meta = read(folder/'builds.json')
    check_replay(folder,meta)
    old = ROOT_DIR.parent/'windows/builds.json'
    pt.require(pt.file_digest(old)==OLD,'baseline build')
    reference = read(old)['cases']
    pt.require(set(reference)==set(meta['cases']) and len(reference)==12, 'entry list')
    for name, build in meta['cases'].items():
        before = reference[name]
        pt.require(dict(build,exe=before['exe'],prebuilt_host_sha256=before['prebuilt_host_sha256'])==before,
                   'program or configuration changed')
        base['cases'][name].update(exe=build['exe'],build=build)
    archived = folder.resolve()==HERE
    if staging:
        pt.require(not archived,'separate replay directory required')
        nonce = secrets.token_hex(16)
    else:
        nonce = read(folder/'plan.json')['run_id']
    pt.require(re.fullmatch('[0-9a-f]{32}',nonce) and nonce!=base['run_id'],'invalid run ID')
    base.update(run_id=nonce,revision=REVISION,checks=meta['checks'],compiler=meta['compiler'])
    # Restore the manifest-bound schedule before setting the new revision.
    source = baseline(ROOT_DIR)
    plans=[]
    for name,label,plan in visit_plans(source,manifest,'daily'):
        cases = {k:dict(base['cases'][k], **fields) for k,fields in manifest['daily'][label].items()}
        plan.update(cases=cases,revision=REVISION,run_id=nonce,compiler=meta['compiler'],checks=meta['checks'])
        plans.append((name,plan))
    pt.require(len(plans)==32 and all(len(p['cases'])==34 for _,p in plans),'visit inventory')
    schedule = {k:pt.seal(p) for k,p in plans}
    if staging:
        write(folder/'plan.json',base)
        write(folder/'schedule.json',schedule)
        (folder/'pin').write_text(pt.seal(base)+'\n')
    pt.require(pt.seal(base)==pt.seal(read(folder/'plan.json'))==(folder/'pin').read_text().strip(),'changed plan')
    pt.require((pt.seal(base)==PUBLISHED)==archived, 'reserved publication or replay identifier')
    pt.require(list(schedule.items())==list(read(folder/'schedule.json').items()),'schedule drift')
    return plans


def stage(work, build, trial, private):
    pt.require(work.is_relative_to('/private/tmp') and not work.exists(), 'private scratch required')
    work.mkdir(mode=0o700)
    folder, scratch=work/'results',work/'private'
    folder.mkdir()
    scratch.mkdir()
    policy(scratch)
    for file in ('builds.json','checks.txt'):
        shutil.copyfile(build/file,folder/file)
    images={}
    for name,p in visits(folder,True):
        target=scratch/name
        source=private/'daily'/p['dataset']
        (target/'input').mkdir(parents=True)
        (target/'answers').mkdir()
        for d in range(1,13):
            shutil.copyfile(source/'input'/str(d),target/'input'/str(d))
        for f,h in p['tools'].items():
            shutil.copyfile(trial/f,target/f)
            pt.require(pt.file_digest(target/f)==h,'changed collector')
        if p['block']==0:
            shutil.copyfile(ROOT_DIR.parent/'field_preflight.py',target/'field_preflight.py')
        for k,c in p['cases'].items():
            shutil.copyfile(source/'answers'/k,target/'answers'/k)
            pt.require(pt.file_digest(target/'input'/str(c['day']))==c['input'] and
                       pt.file_digest(target/'answers'/k)==c['stdout'],'changed fixture')
            if k in images:
                shutil.copytree(images[k],target/k,copy_function=os.link,symlinks=True)
            elif c['lang']=='Mech':
                (target/k).mkdir()
                shutil.copy(build/k/'solver',target/k/'solver')
            else:
                shutil.copytree(trial/k,target/k,symlinks=True)
            images.setdefault(k,target/k)
            pt.require(pt.file_digest(target/k/'solver')==c['exe'],'wrong image')
        write(target/'plan.json',p)
    return folder,scratch


def collect(work,build,trial,private):
    folder,scratch = stage(work,build,trial,private)
    tasks=visits(folder)
    for phase,script in [('preflight','field_preflight.py'), ('samples','collect.py')]:
        with (folder/(phase+'.ndjson')).open('xb') as fp:
            for name,p in tasks:
                if phase=='preflight' and p['block']:
                    continue
                subprocess.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B',script,pt.seal(p)],
                               cwd=scratch/name,stdout=fp,check=True)
    with (folder/'samples.ndjson').open('rb') as src, gzopen(folder/'samples.ndjson.gz','xb',compresslevel=4) as dest:
        shutil.copyfileobj(src,dest)
    report(folder,save=True)


def observations(folder):
    samples=defaultdict(lambda: ([],[],[]))
    records=0
    visit_rows=[]
    with gzopen(folder/'samples.ndjson.gz','rb') as raw, (folder/'preflight.ndjson').open('rb') as checks:
        for name,p in visits(folder):
            if not p['block']:
                check_preflight(checks,p,pt.seal(p))
            order=defaultdict(list)
            count=(p['warmups']+p['rounds'])*len(pt.WINDOWS)*len(p['cases'])
            records+=count
            series=pt.verify_samples(p,events(raw,count,order),pt.seal(p))
            for k,c in p['cases'].items():
                if c['lang']=='Mech':
                    continue
                d=c['day']
                key=f'{d:02}-short'
                for w in pt.WINDOWS:
                    first=[a<b for a,b in zip(order[key,w],order[k,w],strict=True)]
                    triple=series[key,w],series[k,w],first
                    stats, _ = estimates(*triple)
                    visit_rows.append(dict(visit=name,dataset=p['dataset'],day=d,window=w,peer=c['key'],**stats))
                    for col,part in zip(samples[p['dataset'],d,w,c['key']],triple,strict=True):
                        col.extend(part)
        pt.require(not raw.read(1) and not checks.read(1),'surplus evidence')
    pt.require(records==565760 and len(samples)==176,'incomplete inventory')
    pt.require(len(visit_rows)==1408, "visit inventory")
    return samples, visit_rows


def status(rows, prefix=''):
    if all(x[prefix+'high']<1 for x in rows):
        return 'win'
    return 'loss' if any(x[prefix+'low']>1 for x in rows) else 'open'


def results(samples, visit_rows):
    cells=defaultdict(list)
    split=defaultdict(list)
    for (dataset,day,window,peer),(a,b,first) in samples.items():
        tag=(dataset,day,window)
        meta=dict(dataset=dataset,day=day,window=window,peer=peer)
        stats=compare(dataset,(a,b,first))
        ratios = [x/y for x,y in zip(a,b,strict=True)]
        stats['daily_low'], stats['daily_paired_ratio'], stats['daily_high'] = interval(ratios,176)
        cells[tag].append(dict(**meta,**stats))
        for early,order in [(True,'mech_first'),(False,'peer_first')]:
            vals=[x/y for x,y,t in zip(a,b,first,strict=True) if t==early]
            pt.require(len(vals)==1024,'uneven split')
            row=dict(**meta,order=order)
            grouped=[median(vals[j:j+32]) for j in range(0,len(vals),32)]
            for prefix,v in [('',vals),('group_',grouped)]:
                l,m,h=interval(v,352)
                row.update({prefix+'low':l,prefix+'median':m,prefix+'high':h})
                row[prefix+'outcome']=status([row],prefix)
            split[tag].append(row)
    pt.require(len(cells)==96 and len(split)==96,'missing window')
    summary=[]
    for tag in sorted(cells):
        ds,d,w=tag
        rows,orders=cells[tag],split[tag]
        closest=max(rows,key=lambda r:r['median_ratio'])
        summary.append(dict(dataset=ds,day=d,window=w,peer=closest['peer'],mech_ns=closest['mech_ns'],
                            peer_ns=closest['peer_ns'],ratio=closest['median_ratio'],paired=closest['paired_ratio'],
                            upper=max(r['high'] for r in rows),balanced=status(rows),
                            grouped=status(rows,'group_64_'),mirrored=status(rows,'mirror_'),
                            daily=status(rows,'daily_'),joint=status(rows,'all_'),
                            both_orders=status(orders),both_grouped=status(orders,'group_')))
    return {'by-visit.csv':visit_rows,
            'by-window.csv':summary,
            'by-peer.csv':[row for tag in sorted(cells) for row in cells[tag]],
            'by-order.csv':[row for tag in sorted(split) for row in split[tag]]}


def report(folder,save=False):
    tables=results(*observations(folder))
    for file,rows in tables.items():
        encoded=csv_bytes(rows)
        if save:
            with (folder/file).open('xb') as dest:
                dest.write(encoded)
        pt.require(encoded==(folder/file).read_bytes(),'different '+file)
    print('Verified 272 preflights, 565760 process records, 96 windows, 176 pairs, 352 splits')
    for k in ('balanced','grouped','mirrored','daily','joint','both_orders','both_grouped'):
        print(k,dict(Counter(r[k] for r in tables['by-window.csv'])))


def check_reviewer_tables(folder, reviewer):
    """Compare two implementations of the score on one raw session."""
    for filename in ('samples.ndjson.gz','preflight.ndjson','plan.json','schedule.json'):
        pt.require(pt.file_digest(folder/filename)==pt.file_digest(reviewer/filename), 'different run')

    def rows(file):
        with file.open() as f:
            return list(csv.DictReader(f))

    def key(r):
        return tuple(r.get(k) for k in ('dataset','day','window','peer','visit','order'))

    def normalize(r):
        if 'case' in r:
            r['day']=r.pop('case')
        return r

    for name, reference in [
        ('by-visit',rows(reviewer/'passes.csv')),
        ('by-peer',[dict(r,dataset=ds) for ds in ('original','changed','blind-a','blind-b')
                    for r in rows(reviewer/(ds+'.csv'))]),
        ('by-order',rows(reviewer/'split-352.csv'))
    ]:
        original = {key(normalize(r)):r for r in reference}
        checked = rows(folder/(name+'.csv'))
        pt.require(len(original)==len(reference)==len(checked), 'different row count')
        for r in checked:
            other = original.pop(key(r))
            pt.require(r.keys()==other.keys() and all(v==other[k] or float(v)==float(other[k])
                       for k,v in r.items()),'different '+name+' value')
        print(name,len(checked),'rows agree on all fields')
    group = lambda r: (r['dataset'], r['day'], r['window'])
    daily = {group(r):r for r in rows(reviewer/'windows.csv')}
    split = {group(r):r for r in rows(reviewer/'split-summary.csv')}
    for r in rows(folder/'by-window.csv'):
        w, s = daily.pop(group(r)), split.pop(group(r))
        for x,y in [('peer','peer'), ('balanced','outcome'), ('grouped','group_64_outcome'),
                    ('mirrored','mirror_outcome'), ('daily','daily_outcome'), ('joint','all_outcome')]:
            pt.require(r[x]==w[y],'different '+x)
        for x,y in [('ratio','median_ratio'), ('paired','paired_ratio'), ('upper','worst_upper'),
                    ('mech_ns','mech_ns'), ('peer_ns','peer_ns')]:
            pt.require(float(r[x])==float(w[y]),'different '+x)
        pt.require(r['both_orders']==s['outcome'] and r['both_grouped']==s['group_outcome'],
                   'different order results')
    pt.require(not daily and not split, 'missing windows')
    print('All 96 windows match the independent scoring code')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--run',type=Path)
    mode.add_argument('--compare-review',type=Path)
    for name in ['build','trial','private']:
        ap.add_argument('--'+name,type=Path)
    a=ap.parse_args()
    if a.run:
        collect(*(v.resolve() for v in (a.run,a.build,a.trial,a.private)))
    else:
        report(HERE)
        if a.compare_review:
            check_reviewer_tables(HERE,a.compare_review)
