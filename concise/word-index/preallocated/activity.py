"""Check that the parent reserved each log before launch and kept every visit."""
import csv
from datetime import datetime
import gzip
import hashlib
import json
import sys

import study
from study import HERE, PANELS, pt, replay, require


def check(out, rows):
    visits=replay.schedule(out)
    times=[]
    states=[]
    ends=[]
    trajectory=[]
    expected=[(phase,label) for phase in ('preflight','samples') for label,p in visits
              if phase=='samples' or not p['block']]
    for r in rows:
        action=r['action']
        times.append(datetime.fromisoformat(r['time']))
        if action=='waiting':
            continue
        if action=='ready':
            require(r['quiet']>=1 and r['polls']>=r['quiet'],'unverified idle check')
            if not states:
                require(r['quiet']>=7 and r['free_bytes']>=study.HEADROOM,'initial readiness')
        if action=='reservation':
            size,count=study.reserve.capacity(pt,visits)
            size['archive']=size['samples']+size['samples']//50+65536
            require(r['records']==count==565760 and r['request']==size,'different reservation')
            for phase,n in size.items():
                require(r['allocated'][phase]>=n,'short reservation')
        if action in ('start','end'):
            trajectory.append((r['phase'],r['visit']))
            if action=='end':
                ends.append(r)
        states.append(action)
    require(states==['ready','reservation']+['ready','start','end']*36+['verified'],'incomplete activity')
    require(trajectory==[x for label in expected for x in (label,label)],'unexpected visit sequence')
    require(len(ends)==36,'incomplete activity records')
    digest=hashlib.sha256()
    n=0
    compressed=out/'samples.ndjson.gz'
    with gzip.open(compressed,'rb') as f:
        for page in iter(lambda:f.read(1<<20),b''):
            n+=len(page)
            digest.update(page)
    r=rows[-1]
    require(digest.hexdigest()==r['raw_sha256'] and n==r['raw_bytes'] and
            pt.file_digest(compressed)==r['gzip_sha256'] and compressed.stat().st_size==r['gzip_bytes'],
            'changed archive')
    return [times[0].isoformat(),times[-1].isoformat(),n,r['gzip_bytes'],
            sum(bool(e['workers']) for e in ends[:4]),sum(bool(e['workers']) for e in ends[4:]),
            sum(t['action']=='waiting' for t in rows)]


def main():
    study.configure()
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['panel','start_utc','end_utc','raw_bytes','gzip_bytes',
                     'busy_preflight_ends','busy_sample_ends','waiting_events'])
    for panel in PANELS:
        path=HERE/panel
        with (path/'run.log').open() as f:
            entries=[json.loads(line) for line in f if line.startswith('{')]
        writer.writerow([panel,*check(path/'results',entries)])


if __name__=='__main__':
    main()
