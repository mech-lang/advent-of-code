"""Verify every timed answer digest using the independent Advent reference code."""
from pathlib import Path
import json,os,sys
here = Path(__file__).resolve().parent
play = here/'replay' if (here/'replay').exists() else here/'final'
sys.path.insert(0,str(play))
sys.path.insert(0,os.environ['P']+'/qualification')
import protocol as pt
from oracles import reference
plan=json.loads((play/'plan.json').read_bytes())
daily={}
for d in sorted({v['day']for v in plan['cases'].values()}):
    raw = Path(sys.argv[1])/str(d)
    record = Path(os.environ['P'])/f'day-{d:02}'/('expanded-timings.json' if d==1 else 'measurements.json')
    info=json.loads(record.read_bytes())['inputs']['puzzle']
    actual=json.loads(json.dumps(reference(d,raw)))
    if pt.file_digest(raw)!=info['sha256'] or pt.render(d,actual)!=pt.render(d,info['answers']):
        raise ValueError(('reference disagreement',d))
    daily[d]=dict(sha256=info['sha256'],answers=actual)
    for k,row in plan['cases'].items():
        if row['day']!=d:continue
        adapter=pt.FORMATS.get((row['key'],row['variant']),'lines')
        if row['input']!=info['sha256'] or row['adapter']!=adapter or row['stdout']!=pt.digest(pt.render(d,actual,adapter)):
            raise ValueError(k)
print(json.dumps(daily,indent=2))
