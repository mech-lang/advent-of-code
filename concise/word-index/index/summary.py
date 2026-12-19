from collections import defaultdict
import csv,sys
from statistics import median
from balanced_report import interval
r=defaultdict(lambda:defaultdict(dict))
for row in csv.DictReader(open(sys.argv[1])):
 if int(row['round'])>=0:r[row['full'],int(row['length']),int(row['kind'])][row['arm']][row['round']]=float(row['time_ns'])/int(row['repeats'])
w=csv.writer(sys.stdout,lineterminator='\n')
w.writerow(('full','n','kind','arm','ns','base_ns','low','paired','high','us'))
for tag,arms in r.items():
 orig=arms['before']
 for k,data in arms.items():
    if k=='before':continue
    w.writerow((*tag,k,round(median(data.values()),1),round(median(orig.values()),1),*[round(v,4) for v in interval([v/orig[i] for i,v in data.items()],len(r)*(len(arms)-1))],round(median([(v-orig[i])/1e3 for i,v in data.items()]),3)))
