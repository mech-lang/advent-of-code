"""Replay identities, independent oracles and all measured ratios."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import csv
import json
import sys

import study
from paired import compare, inventory, checks, read, pt, require

ROOT = Path(__file__).resolve().parent
KEY = '02-short'


def identities():
    old,new = [inventory(ROOT/arm) for arm in study.ARMS]
    require(old == inventory(ROOT.parent/'scales/scale'), 'previous inventory')
    checks(ROOT/'proof',new)
    require((ROOT/'proof/additional.txt').read_bytes()==(ROOT.parent/'scales/scale/additional.txt').read_bytes(),
            'audit answers')
    changed = set()
    for k, before in old.items():
        after = new[k]
        require(dict(before,exe=after['exe'],obj=after['obj'],object_sha256=after['obj'])==after,
                'dependencies, host or options '+k)
        if before['obj']!=after['obj']:
            changed.add(k)
        require((before['obj']==after['obj'])==(before['exe']==after['exe']), 'image change')
    require(changed=={KEY},'application changes '+str(changed))
    entries={'base':old[KEY], 'proof':new[KEY]}
    objects = (ROOT/'objects.txt').read_text().splitlines()
    public = ROOT/'public'
    for arm,line in zip(study.ARMS,objects,strict=True):
        tag, text = line.split(' ',1)
        r = json.loads(text)
        case = entries[arm]
        require(tag==arm and r['exe']==case['exe'] and r['obj']==case['obj']
                and r['host']==case['prebuilt_host_sha256'], 'object identity')
        builds = read(public/(arm+'.json'))
        require(list(builds)==study.NAMES, 'program set')
        for name,data in builds.items():
            require(data['compiler']==read(ROOT/arm/'builds.json')['compiler']
                    and data['config']==read(public/'base.json')[name]['config']
                    and data['host']==read(public/'base.json')[name]['host']
                    and data['source']==pt.file_digest(ROOT/(name+'.mec')), 'public identity '+name)
    count = failures = 0
    with (public/'cases.csv').open() as f:
        rows = csv.reader(f)
        require(next(rows)==study.FIELDS,'case header')
        for actual, expected in zip(rows,study.cases(public,False),strict=True):
            require(actual==list(map(str,expected)),'independent oracle')
            count+=1
            failures+=int(actual[5]!=str(0))
    require(count==4720 and failures>0,'case count')
    return entries


def verify():
    if not __debug__: raise RuntimeError('assertions required')
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        digest,name=line.split('  ',1)
        require(pt.file_digest(ROOT/name)==digest,'changed pin '+name)
    entries=identities()
    buf=StringIO()
    with redirect_stdout(buf):
        study.measure.report(ROOT/'public')
    require(buf.getvalue()==(ROOT/'public/summary.csv').read_text(),'public measurements')
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('study case window arm base_us proof_us paired_delta_us lower ratio upper'.split())
    results=list(compare(ROOT/'paired',2,entries))
    require(len(results)==8,'incomplete pilot')
    w.writerows(results)


if __name__=='__main__':
    verify()
