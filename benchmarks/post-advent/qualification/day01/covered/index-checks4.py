import sys,json,hashlib,subprocess as sp,random
from pathlib import Path
from collections import Counter
from math import prod
from itertools import chain

def sha(b):return hashlib.sha256(b).hexdigest()
def fixtures(seed, n):
 rng=random.Random(seed)
 for i in range(n):
  length=[7,10,100,1000,2012,10000][i%6]
  low=[0,113,10888,(1<<64)-2048][i//6%4]
  width=[4,12,32,1040,2000][i//2%5]
  qs=[low+rng.randrange(width) for _ in range(4)]
  if i%3==0:qs[1]=qs[0]
  if i%4==1:qs[2]=(1<<64)-1
  if i%5==3:qs.reverse()
  samples=[low+rng.randrange(width) for _ in range(length)]
  if i%3==0:samples.extend(qs[:2])
  if i%2==0:samples.extend([0,(1<<64)-1])
  if i%3==1:qs.sort()
  if i%4==0:qs=[low+j for j in range(4)]
  yield 'probe-keys', qs+samples, [samples.count(x) for x in qs]
  yield 'probe-range', samples, [samples.count(x) for x in range(1,5)]
  u=rng.sample(range(0,min(90000,length*2)),k=rng.randint(6,min(800,length)))
  data=u+rng.choices(u,k=length-len(u))
  rng.shuffle(data)
  hist=Counter(data);order=sorted(hist,key=lambda x:(-hist[x],x))
  for src in ('m1','equivalent1'):yield src,data,[prod(order[:3]),prod(order[-3:])]
def run(root,n,seed):
 badges={}
 for src in ('m1','equivalent1','probe-keys','probe-range'):
  badges[src]=json.loads((root/(src+'.build')).read_text())
  assert badges[src]['exe']==sha((root/src).read_bytes())
  if badges[src]['profile']!='thin-general-v1':
   assert (bool({'_mech_thin_scratch_bytes','_calloc'}.intersection(badges[src]['imports']))) == (src != 'probe-range')
  assert not any(v in x for x in badges[src]['imports'] for v in ('histogram','sort_ends','ranked','stdin_bytes'))
  assert ('_mech_thin_sort_indices' in badges[src]['imports']) == (src in ('m1','equivalent1'))
 for i,(src,data,answers) in enumerate(fixtures(seed,n)):
  raw=('\n'.join(map(str,data))+('\n' if i//4%2 else '')).encode()
  expected=('\n'.join(map(str,answers))+'\n').encode()
  r=sp.run([root/src],input=raw,capture_output=True,timeout=6)
  if r.stdout!=expected or r.returncode or r.stderr:raise ValueError((i,src,answers,r.returncode,r.stdout,r.stderr[:128]))
  print(json.dumps([i,src,len(data),badges[src]['exe'],sha(raw),sha(expected),sha(r.stdout)]))
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),int(sys.argv[2]),int(sys.argv[3]))
