import csv,sys
from statistics import median
from balanced_report import interval
from collections import defaultdict
rows=defaultdict(lambda:defaultdict(dict))
for r in csv.DictReader(open(sys.argv[1])):
 if int(r['round'])>=0:rows[r['day']][r['arm']][int(r['round'])]=int(r['ns'])
for d, arms in rows.items():
 a=arms['base']
 for k,b in arms.items():
    if k=='base': continue
    print(d,k,len(b),round(median(a.values())/1000,1),round(median([b[i]-a[i] for i in a])/1000,1),*[round(x,4) for x in interval([b[i]/a[i] for i in a],len(rows)*(len(arms)-1))])
