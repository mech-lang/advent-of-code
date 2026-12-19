"""Additional launch diagnostics. Timing marks are already present in the driver."""
import daily_panel as daily
from balanced_study import pt,ROOT_DIR
from field_study import policy,write
from pathlib import Path
import csv,sys,secrets,subprocess,shutil,json
from statistics import median
from collections import defaultdict

def stage(build,trial,private,work):
    pt.require(not work.exists() and work.is_relative_to('/private/tmp'),'private directory')
    work.mkdir(mode=0o700)
    policy(work)
    ps=[p for _,p in daily.visits(daily.HERE) if p['dataset']=='original']
    p=ps[0]
    wd=work/'private'
    for name in ('input','answers'):
        (wd/name).mkdir(parents=True)
    for f,h in p['tools'].items():
        shutil.copyfile(trial/f,wd/f)
        pt.require(pt.file_digest(wd/f)==h,'changed driver')
    for k,c in p['cases'].items():
        data=str(c['day'])
        for name in ('input/'+data,'answers/'+k):
            shutil.copyfile(private/'daily/original'/name,wd/name)
        if c['lang']=='Mech':
            (wd/k).mkdir()
            shutil.copy(build/k/'solver',wd/k/'solver')
        else:
            shutil.copytree(trial/k,wd/k,symlinks=True)
        pt.require(pt.file_digest(wd/k/'solver')==c['exe'],'wrong image')
    code=(wd/'collect.py').read_text()
    for a,b in [('return ns, out_hash','return ns, out_hash, [t0-begin, trace.done[trace.count-1]-t0, end-trace.done[trace.count-1]]'),
                ('ns, output = measure(', 'ns, output, parts = measure('),
                ('json.dumps(record(pin, event, seal(case), ns, output),','json.dumps([record(pin, event, seal(case), ns, output),parts],')]:
        pt.require(code.count(a)==1,'collector patch')
        code=code.replace(a,b)
    (wd/'collect.py').write_text(code)
    p=dict(p,run_id=secrets.token_hex(16),study='diagnostic',tools=dict(p['tools'],**{'collect.py':pt.file_digest(wd/'collect.py')}))
    write(wd/'plan.json',p)
    write(work/'plan.json',p)
    print(pt.seal(p))
def verify(work):
    p=daily.read(work/'plan.json')
    rows=[]
    with open(work/'events.ndjson') as inp:
        for raw in inp:rows.append(json.loads(raw))
    pt.verify_samples(p,[r for r,_ in rows],pt.seal(p))
    with open(work/'phases.csv','w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(('round','day','window','slot','key','ns','send','reply','wait'))
        for ((event,identity,ns,digest,h),parts) in rows:
            pt.require((event[2]=='launch' and ns==sum(parts)) or (event[2]=='resident' and ns==parts[1]),'phase check')
            w.writerow((*event,ns,*parts))
    for win in pt.WINDOWS:
        rounds=defaultdict(dict)
        for ((r,d,window,i,k),_,ns,*_),parts in rows:
            if d==1 and window==win and r>=0:rounds[r][k]=[i,ns,*parts]
        for first in ('01-short','p01'):
            block=[x for x in rounds.values() if x[first][0]<x['p01' if first=='01-short' else '01-short'][0]]
            for k in ('01-short','p01','delta'):
                values=[[x['01-short'][j]-x['p01'][j] if k=='delta' else x[k][j] for x in block] for j in range(1,5)]
                print(win,first,k,len(block),*[round(median(v)/1000,2) for v in values])
if __name__=='__main__':
    if len(sys.argv)==2:verify(Path(sys.argv[1]))
    else: stage(*(Path(x).resolve() for x in sys.argv[1:]))
