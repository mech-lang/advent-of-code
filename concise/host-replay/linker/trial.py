"""Small launch-only development comparison, with both orders and byte comparisons."""
import csv,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from random import Random
def digest(v):return hashlib.sha256(v).hexdigest()
root, fixtures=map(Path,sys.argv[1:3])
cases=sys.argv[3:]
days=sorted(k.name for k in (root/cases[0]).iterdir() if k.is_dir())
rng=Random(10490198)
env={'LC_ALL':'C','PATH':'/usr/bin:/bin','TMPDIR':'.','HOME':'.'}
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(('day','arm','round','index','input','answer','image','ns'))
def trial(day,arm,r,i,data,answer):
  wd=root/arm/day
  ident=digest((wd/'solver').read_bytes())
  t0=time.perf_counter_ns()
  p=subprocess.Popen(['./solver'],cwd=wd,stdout=subprocess.PIPE,stdin=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
  stdout,stderr=p.communicate(input=data)
  t=time.perf_counter_ns()-t0
  if t<=0 or stderr or stdout!=answer or p.returncode:raise ValueError((day,arm,r))
  out.writerow((day,arm,r,i,digest(data),digest(answer),ident,t))
for r in range(-4,256,2):
    rng.shuffle(days)
    for day in days:
        data=(fixtures/'input'/str(int(day[:2]))).read_bytes()
        answer=(fixtures/'answers'/day).read_bytes()
        order=rng.sample(cases,len(cases))
        for j in range(2):
            for i,arm in enumerate(order[::1 if j==0 else -1]):
                trial(day,arm,r+j,i,data,answer)
