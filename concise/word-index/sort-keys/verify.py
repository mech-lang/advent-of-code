"""Rebuild both comparisons from the pinned study and unaggregated events."""
import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
import sys

import study
from paired import checks, compare, inventory, pt, read, require

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'vector'


def check_builds():
    base, keys = inventory(OLD), inventory(ROOT)
    checks(ROOT, keys)
    require((ROOT/'additional.txt').read_bytes()==(OLD/'additional.txt').read_bytes(),'changed audit checks')
    require(sum(x['loc'] for x in keys.values())==424,'different application size')
    for k,x in base.items():
        y=keys[k]
        if k=='01-short':
            require(x['obj']!=y['obj'] and x['exe']!=y['exe'] and
                    dict(x, obj=y['obj'], object_sha256=y['obj'], exe=y['exe'])==y, 'unexpected Day 1 build')
        else:
            require(x==y, f'unexpected build change {k}')
    logs=(ROOT/'cli.txt').read_text().splitlines()
    tests=[s for s in logs if s.startswith("test public_thin_host_")]
    require(len(tests)==len(set(tests))==99 and all(t.endswith(' ... ok') for t in tests)
            and 'test public_thin_host_preserves_tied_rows_with_canonical_columns ... ok' in tests
            and any(s.startswith('test result: ok. 99 passed; 0 failed; 0 ignored') for s in logs),'CLI discovery')
    for arm,folder in zip(study.ARMS,(OLD,ROOT),strict=True):
        cli=read(folder/'builds.json')['compiler']
        images=read(ROOT/(arm+'.json'))
        require(tuple(images)==study.EXAMPLES and all(im['compiler']==cli for im in images.values()),'compiler')
    with (ROOT/'cases.csv').open() as f:
        r=csv.reader(f)
        require(next(r)==study.FIELDS,'changed header')
        count=0
        for row,expected in zip(r,study.rows(ROOT,False),strict=True):
            require(row==list(map(str,expected)),'public outcomes')
            count+=1
        require(count==618,'missing checks')
    return {'base':base['01-short'],'keys':keys['01-short']}


def verify():
    if not __debug__:
        raise RuntimeError('assertions required')
    for line in (ROOT/'PLAN.sha256').read_text().splitlines():
        digest,rel=line.split('  ',1)
        require(pt.file_digest(ROOT/rel)==digest,'changed plan input '+rel)
    builds=check_builds()
    study.settings()
    buf=io.StringIO()
    with redirect_stdout(buf):
        study.measure.report(ROOT)
    require(buf.getvalue()==(ROOT/'summary.csv').read_text(),'changed public estimates')
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow("study case window arm base_us candidate_us paired_delta_us lower ratio upper".split())
    results=list(compare(ROOT/'paired',1,builds))
    require(len(results)==8,'missing paired result')
    writer.writerows(results)


if __name__=='__main__':
    verify()
