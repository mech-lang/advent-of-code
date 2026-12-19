"""Validate the checked scan comparison, including raw signal and Day 2 samples."""
import csv
import gzip
import io
import json
from collections import defaultdict
from contextlib import redirect_stdout
from pathlib import Path
from random import Random
from statistics import median

from balanced_inputs import baseline
from balanced_report import events, interval
from balanced_study import ROOT_DIR, pt
from evidence import check_replay
from focus_study import script
import signal_trial

HERE = Path(__file__).resolve().parent
PIN = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'


def read(path):
    return json.loads(path.read_bytes())


def verify():
    require = pt.require
    require(pt.file_digest(ROOT_DIR / 'inputs.json')==PIN, 'input record')
    inputs = read(ROOT_DIR / 'inputs.json')['daily']
    original = HERE.parent / 'transfers/textout'
    builds = {}
    for arm, path in [('base',original),('borrow',HERE)]:
        meta = read(path/'builds.json')
        check_replay(path,meta)
        builds[arm]=meta['cases']
    key='02-short'
    require(set(builds['base'])==set(builds['borrow'])=={f'{n:02}-short' for n in range(1,13)},'build count')
    for name, b in builds['borrow'].items():
        old=builds['base'][name]
        permitted={'prebuilt_host_sha256'}
        if name==key:
            permitted.update(['obj','object_sha256','exe'])
        require(dict(old,**{k:b[k] for k in permitted})==b and b['obj']==b['object_sha256']
                and (name==key)==(old['exe']!=b['exe']), 'unexplained program change')
    rows=set()
    for row in csv.DictReader((HERE/'private.csv').read_text().splitlines()):
        k, d = row['key'], row['dataset']
        target = inputs[d][k]
        require((k,d) not in rows and row['input']==target['input'] and
                row['image']==builds['borrow'][k]['exe'] and
                row['output']==row['expected']==target['stdout'], 'changed check')
        rows.add((k,d))
    require(rows=={(k,d) for k in builds['borrow'] for d in inputs}, 'missing checks')
    root=HERE/'signal'
    logs=[json.loads(t) for t in (root/'checks.ndjson').read_text().splitlines()]
    require(len(logs)==4,'signal checks')
    for name in ('peaks','literal'):
        a,b=[next(l for l in logs if l['command']==f'{name}-{arm}') for arm in ('textout','borrow')]
        for info in (a,b):
            require((info['checks'],info['accepted'],info['rejected'])==(200,141,59),'control count')
        require(a['checks_sha256']==b['checks_sha256'] and (a['obj']==b['obj'])==(name=='literal')
                and a['reader']=='_mech_thin_stdin_text'
                and b['reader']=='_mech_thin_stdin_'+('text' if name=='literal' else 'bytes'),
                'changed projection or result')
    buf=io.StringIO()
    with redirect_stdout(buf):
        signal_trial.report(root)
    require(buf.getvalue()==(root/'summary.txt').read_text(),'signal comparison')
    v=HERE/'trial'
    plans=read(v/'pilot.json')
    pins=read(v/'seals.json')
    require(list(inputs)==list(plans)==list(pins) and len(plans)==4, 'incomplete visit')
    uid=plans['original']['run_id']
    rng=Random(72011593)
    ref=baseline(ROOT_DIR)
    code=script(2)
    tools=dict(ref['tools'],**{'protocol.py':pt.digest(code)})
    validate={}
    exec(code,validate)
    print('dataset window earlier_us current_us paired_delta_us lower ratio upper')
    with gzip.open(v/'samples.ndjson.gz','rb') as f:
        for d, plan in plans.items():
            cases={}
            for arm, roster in builds.items():
                b=roster[key]
                cases[arm]=dict(ref['cases'][key],key=arm,exe=b['exe'],build=b,**inputs[d][key])
            expected=dict(ref,run_id=uid,seed=rng.getrandbits(63),tools=tools,study='development',
                          compiler=None,checks=None,dataset=d,cases=cases,rounds=1024)
            require(plan==expected and list(cases)==list(plan['cases']) and pins[d]==pt.seal(plan)
                    and plan['warmups']==4, 'different plan')
            bins=validate['verify_samples'](plan,events(f,1028*2*2,defaultdict(list)),pins[d])
            for window in pt.WINDOWS:
                x,y=bins['base',window],bins['borrow',window]
                pairs=list(zip(x,y,strict=True))
                require(len(pairs)==1024 and all(a>0 and b>0 for a,b in pairs),'unusable pair')
                print(d,window,median(x)/1000,median(y)/1000,median(b-a for a,b in pairs)/1000,
                      *interval([b/a for a,b in pairs],8))
        require(not f.read(1),'extra records')


if __name__=='__main__':
    verify()
