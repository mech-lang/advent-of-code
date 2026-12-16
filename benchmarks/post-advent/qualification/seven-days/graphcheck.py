"""Exercise row-width transitions, duplicate elimination, high degree and fallback."""
import subprocess,random,hashlib,json,sys
from pathlib import Path
from collections import defaultdict,deque
def generate():
    yield [(1,1),(1,0),(1,2),(1,0),(3,2),(2,1),(0,3)]
    for maximum in [255,256,9999,10000,65533,65534,65535,65536,2**32+21]:
        yield [(1,0),(0,maximum),(maximum,27),(maximum,2),(0,1),(1,1)]
    r=random.Random(4199)
    for i in range(100):
        n=r.randrange(25,320)
        vertices=[1,0]+r.sample(range(2,[500,9999,65535,130000][i%4]),n)
        edges=list(zip(vertices,vertices[1:]))
        if i%3==0:edges+=list(zip(vertices[::2],vertices[3::2]))
        elif i%3==1:edges+=[(1,k) for k in vertices[3:]]
        edges+=edges[::4]+[(y,x) for x,y in edges[1::3]]
        r.shuffle(edges)
        yield edges
    for n in (65534,65535):
        yield [(1,0),(0,2)]+[(i,i+1)for i in range(2,n)]
def main(p):
    digest=lambda b:hashlib.sha256(b).hexdigest()
    exe=digest(p.read_bytes())
    for i,edges in enumerate(generate()):
        adj=defaultdict(set);raw=defaultdict(list)
        for a,b in edges:
            adj[a].add(b);adj[b].add(a);raw[a].append(b)
        todo=deque([1]);dist={1:0}
        while todo:
            u=todo.popleft()
            for v in adj[u]:
                if v not in dist:dist[v]=dist[u]+1;todo.append(v)
        text='\n'.join(str(k)+'-'+','.join(map(str,vs)) for k,vs in raw.items())+'\n'
        want=(','.join(f'{k}={d}' for k,d in sorted(dist.items()))+'\n').encode()
        r=subprocess.run([p],input=text.encode(),capture_output=True,timeout=15)
        if (r.returncode,r.stdout,r.stderr)!=(0,want,b''):
            raise ValueError((i,r.returncode,len(want),len(r.stdout),want[:80],r.stdout[:80],r.stderr[:200]))
    if exe!=digest(p.read_bytes()):raise ValueError('exe changed')
    print(json.dumps(dict(name='graph distances',exe=exe,cases=i+1)))
if __name__=='__main__':main(Path(sys.argv[1]))
