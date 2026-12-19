"""Verify controlled codegen comparisons and the independent instrumented executions."""
import csv
from hashlib import sha256
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'stages'))

from transfer_cases import examples as tier_cases, digest
from paired import compare, inventory, read, require
from trace_positions import ARMS, KEY, report


def verify():
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    ref=inventory(HERE.parent/'first')[KEY]
    checks=(HERE/'checks.txt').read_text().splitlines()
    require(len(checks)==2*len(ARMS),'missing check')
    actors={}
    compilers=set()
    examples=set()
    images=list(csv.DictReader((HERE/'images.csv').open()))
    require([r['variant'] for r in images]==ARMS,'wrong arms')
    for i,arm in enumerate(ARMS):
        data=read(HERE/arm/'builds.json')
        compilers.add(data['compiler'])
        case=data['cases'][KEY]
        require(case==dict(ref,exe=case['exe'],obj=case['obj'],object_sha256=case['obj'])
                and images[i]['obj']==case['obj'] and images[i]['exe']==case['exe']
                and data['variant']==arm and (i!=0 or case==ref),'build mismatch')
        check=json.loads(checks[2*i+1])
        require(checks[2*i]==f"{KEY} {ref['loc']} nonblank lines" and check['exe']==case['exe']
                and check['day']==8 and check['check']=='password' and check['count']==40,'check mismatch')
        examples.add((check['seed'],check['ordered_sha256']))
        actors['base' if arm=='stock' else arm]=case
    require(len(compilers)==len(examples)==1 and len(set(r['exe'] for r in images))==len(ARMS),
            'unexpected compiler, examples or duplicate')
    tests = [digest(data)+digest(expected) for data,expected in tier_cases()]
    signature = digest(''.join(tests).encode())
    require(len(tests)==96,'unexpected test count')
    for stem,objects in [('direct',1),('tiers',5)]:
        rows = list(csv.DictReader((HERE/(stem+'.csv')).read_text().splitlines()))
        require([r['placement'] for r in rows]==ARMS,'incomplete tier comparison')
        for row in rows:
            require(row['digest']==signature and int(row['tests'])==len(tests),'wrong oracle')
            for field in ['object','executable']:
                require(len(bytes.fromhex(row[field]))==sha256().digest_size,'missing digest')
        require(len({r['object'] for r in rows})==objects,'unexpected number of distinct objects')
    probe=io.StringIO()
    with redirect_stdout(probe):
        report(HERE)
    require(probe.getvalue()==(HERE/'profile-summary.csv').read_text(),'profile changed')
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('study,case,window,arm,base_us,candidate_us,paired_delta_us,lower,ratio,upper'.split(','))
    w.writerows(compare(HERE/'visit',8,actors))


if __name__=='__main__':
    verify()
