"""Replay two uninstrumented series and the separate EOF-to-write probes."""
from contextlib import redirect_stdout
from pathlib import Path
from io import StringIO
import csv,json,sys
import probe
from paired import compare, checks, inventory, require, pt, read

ROOT=Path(__file__).resolve().parent
KEY='08-short'


def identities():
    prior,current=[inventory(ROOT/a) for a in probe.ARMS]
    checks(ROOT/'scale',current)
    require(prior==inventory(ROOT.parent/'sort-keys'),'changed control builds')
    require((ROOT/'scale/additional.txt').read_bytes()==(ROOT.parent/'sort-keys/additional.txt').read_bytes(),'audit')
    for k,x in prior.items():
        y=current[k]
        if k==KEY:
            require(x['obj']!=y['obj'] and x['exe']!=y['exe'] and dict(x,exe=y['exe'],object_sha256=y['obj'],obj=y['obj'])==y,
                    'application change')
        else:
            require(x==y,'other program changed '+k)
    refs={'stock':prior[KEY],'scale':current[KEY]}
    objects=(ROOT/'objects.txt').read_text().splitlines()
    require(len(objects)==2,'object data')
    for arm,line in zip(probe.ARMS,objects,strict=True):
        tag,info=line.split(' ',1)
        obj=json.loads(info)
        image=refs[arm]
        require(tag==arm and obj['exe']==image['exe'] and obj['obj']==image['obj']
                and obj['host']==image['prebuilt_host_sha256'],'object mapping')
        records=read(ROOT/'public'/(arm+'.json'))
        require(list(records)==list(probe.NAMES) and all(x['compiler']==read(ROOT/arm/'builds.json')['compiler']
                    and x['host']==obj['host'] for x in records.values()),'transfer inventory')
    with (ROOT/'public/cases.csv').open() as f:
        r=csv.reader(f)
        require(next(r)==probe.FIELDS,'transfer header')
        count=0
        for row,expected in zip(r,probe.cases(ROOT/'public',False),strict=True):
            require(row==list(map(str,expected)),'transfer result')
            count+=1
        require(count==1200,'case count')
    return {'base': prior[KEY], 'scale': current[KEY]}


def verify():
    if not __debug__: raise RuntimeError('assertions required')
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        digest,name=line.split('  ',1)
        require(pt.file_digest(ROOT/name)==digest,'changed pin '+name)
    refs=identities()
    for method,directory in [(probe.stages.report,ROOT),(probe.measure.report,ROOT/'public')]:
        buf=StringIO()
        with redirect_stdout(buf):
            method(directory)
        require(buf.getvalue()==(directory/'summary.csv').read_text(),'changed diagnostic result')
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('study case window arm stock_us scale_us paired_delta_us lower ratio upper'.split())
    results=list(compare(ROOT/'paired',8,refs))
    require(len(results)==8,'missing window')
    writer.writerows(results)


if __name__=='__main__':
    verify()
