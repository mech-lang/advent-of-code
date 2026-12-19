from pathlib import Path
from statistics import median
import csv,sys,collections
from balanced_report import interval
import phases
from balanced_study import pt
def report(root):
 w=csv.writer(sys.stdout,lineterminator='\n')
 w.writerow('control window first n delta_us input_ready_us answer_us wait_us lower ratio upper'.split())
 for case in ['phases','same-mech','same-c']:
  for win in ['launch','resident']:
   r=collections.defaultdict(dict)
   with open(root/case/'phases.csv') as f:
    for x in csv.DictReader(f):
      if x['day']=='1' and x['window']==win and int(x['round'])>=0:
       r[x['round']][x['key']]=[int(x[v]) for v in ['slot','ns','send','reply','wait']]
   pt.require(len(r)==256,'trial')
   for first in ['01-short','p01']:
    comp=[(x['01-short'],x['p01']) for x in r.values() if (x['01-short'][0]<x['p01'][0])==(first=='01-short')]
    pt.require(len(comp)==128,'missing order')
    diff=[round(median([(a[i]-b[i])/1000 for a,b in comp]),3) for i in [1,2,3,4]]
    if win=='resident':diff[1]=diff[3]=''
    w.writerow([case,win,first,len(comp),*diff,*[round(v,6) for v in interval([a[1]/b[1] for a,b in comp],12)]])
if __name__=='__main__':report(Path(sys.argv[1]))
