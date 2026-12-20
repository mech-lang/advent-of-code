"""Exploratory, unadjusted absolute launch medians by slot and preceding program."""
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
from statistics import median
import sys

def inspect(path, groups):
    with gzip.open(path/'samples.ndjson.gz','rb') as raw:
        for _ in range(32):
            prev = None
            for i in range(-4,256):
                for _ in range(68):
                    (n,day,w,pos,key),_,ns,_,_ = json.loads(next(raw))
                    if n!=i or type(ns) is not int or ns<=0:
                        raise ValueError('invalid event')
                    if n>=0 and w=='launch':
                        groups[key,'slot',str(pos+1)].append(ns)
                        if pos==0:
                            groups[key,'previous program',prev[0]].append(ns)
                            groups[key,'previous window',prev[1]].append(ns)
                    prev = key,w
        if raw.read(1):
            raise ValueError('trailing data')


def main(root, reference):
    groups = defaultdict(list)
    if reference:
        inspect(root,groups)
    else:
        for i in range(1,9):
            inspect(root/f'p{i:02d}'/'results',groups)
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['program','by','condition','n','median_us'])
    if sum(len(v) for (_,by,_),v in groups.items() if by=='slot') != (1 if reference else 8)*278528:
        raise ValueError('wrong launch count')
    for key, v in sorted(groups.items()):
        out.writerow([*key,len(v),median(v)/1000])


if __name__=='__main__':
    main(Path(sys.argv[1]),'--reference' in sys.argv)
