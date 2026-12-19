"""Verify the early-exit study and reproduce all 23 matched comparisons."""
import csv
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent/'stages'
sys.path.insert(0,str(PREVIOUS))

from paired import checks, compare, inventory, require
from cases import cases, digest
from compile_queries import QUERIES, HEAD
import transfer


def records(name):
    return [json.loads(line) for line in name.read_text().splitlines()]


def public_cases():
    runs = records(HERE/'query-checks.ndjson')
    require(len(runs)==2*len(QUERIES),'query count')
    for name,body in QUERIES.items():
        expected = [[digest(data),rc,digest(out),digest(err)]
                    for which,data,(rc,out,err) in cases() if which==name]
        require(expected, 'empty query')
        a,b = [next(r for r in runs if (r['arm'],r['case'])==(arm,name)) for arm in transfer.ARMS]
        require(a['source']==b['source']==digest((HEAD+body).encode())
                and a['host']==b['host'] and a['checks']==b['checks']==expected,'query changed')
        if name=='crossing':
            require(a['obj']!=b['obj'],'unchanged range')
    baseline=records(PREVIOUS/'controls.ndjson')
    signals=records(HERE/'early-controls.ndjson')
    require(len(signals)==4,'signal count')
    for key in ['peaks','literal']:
        a,b=[next(r for r in signals if r['command']==key+'-'+arm) for arm in ['stream','early']]
        require(a in baseline and a['obj']!=b['obj'] and a['exe']!=b['exe'] and
                dict(a,command=b['command'],obj=b['obj'],exe=b['exe'])==b,'signal test changed')
    buf=io.StringIO()
    with redirect_stdout(buf):
        transfer.report(HERE)
    require(buf.getvalue()==(HERE/'summary.csv').read_text(),'transfer timing mismatch')


def verify():
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    base, current = inventory(PREVIOUS), inventory(HERE)
    checks(HERE,current)
    key='02-short'
    for k,old in base.items():
        b=current[k]
        if k==key:
            require(dict(old,obj=b['obj'],object_sha256=b['obj'],exe=b['exe'])==b and
                    old['exe']!=b['exe'] and old['obj']!=b['obj'],'expected one new application')
        else:
            require(b==old, 'unexpected change')
    public_cases()
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('study,case,window,arm,base_us,candidate_us,paired_delta_us,lower,ratio,upper'.split(','))
    writer.writerows(compare(HERE/'paired',2,{'base':base[key],'early':current[key]}))


if __name__=='__main__':
    verify()
