"""Replay the development panel. No peer timings or input contents are required."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import csv, gzip, json, sys

from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from focus_study import script

HERE = Path(__file__).resolve().parent
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'
def load(f):
    return json.loads(f.read_bytes())

def verify():
    pt.require(pt.file_digest(ROOT_DIR/'inputs.json') == PIN, 'workloads')
    inputs = load(ROOT_DIR/'inputs.json')['daily']
    menus = {'base': HERE.parent/'ordered', 'guard': HERE.parent/'guards', 'frame': HERE}
    builds = {a:load(b/'builds.json')['cases'] for a,b in menus.items()}
    images = builds['frame']
    pt.require(set(images)=={f'{day:02}-short' for day in range(1,13)}, 'incomplete panel')
    for key in images:
        old,new=builds['guard'][key],images[key]
        changes={k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}
        pt.require(changes==({'prebuilt_host_sha256','exe'} if key=='05-short' else set()),'host selection')
        pt.require(new['obj']==new['object_sha256'], 'object mismatch')
    checked=set()
    for row in csv.DictReader((HERE/'private.csv').open()):
        k,d=row['key'],row['dataset']
        case=inputs[d][k]
        pt.require((k,d) not in checked and row['input']==case['input']
                   and row['output']==row['expected']==case['stdout'] and row['image']==images[k]['exe'],'private')
        checked.add((k,d))
    pt.require(checked=={(k,d) for k in images for d in inputs},'missing checks')
    key='05-short'
    arms=list(menus)
    ref=baseline(ROOT_DIR)
    code=script(5)
    tools=dict(ref['tools'],**{'protocol.py':pt.digest(code)})
    validator={}
    exec(code,validator)
    plans=load(HERE/'pilot.json')
    seals=load(HERE/'visit-hashes.json')
    pt.require(plans.keys()==inputs.keys()==seals.keys() and len(plans)==4, 'inputs')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('input window baseline candidate pairs baseline_us candidate_us paired_delta_us lower ratio upper'.split())
    with gzip.open(HERE/'samples.ndjson.gz','rb') as raw:
        for label,plan in plans.items():
            pt.require(plan['dataset']==label and plan['study']=='development' and plan['tools']==tools
                       and list(plan['cases'])==arms and (plan['rounds'],plan['warmups'])==(1024,4)
                       and pt.seal(plan)==seals[label], 'changed visit')
            for a in arms:
                build=builds[a][key]
                case=dict(ref['cases'][key],key=a,exe=build['exe'],build=build,**inputs[label][key])
                pt.require(case==plan['cases'][a],'changed program or input')
            bins=validator['verify_samples'](plan, events(raw,1028*3*2,defaultdict(list)), seals[label])
            for window in pt.WINDOWS:
                for left,right in [('base','guard'),('guard','frame'),('base','frame')]:
                    x,y=bins[left,window],bins[right,window]
                    pairs=list(zip(x,y,strict=True))
                    pt.require(len(pairs)==1024 and all(a>0 and b>0 for a,b in pairs),'missing observations')
                    ci=interval([b/a for a,b in pairs],24)
                    out.writerow([label,window,left,right,len(pairs),median(x)/1000,median(y)/1000,
                                  median(b-a for a,b in pairs)/1000,*ci])
        pt.require(not raw.read(1),'extra samples')

if __name__=='__main__':
    verify()
