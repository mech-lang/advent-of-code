"""Independent reference calculations for general-purpose Mech programs."""
from collections import defaultdict, deque
from hashlib import sha256
from pathlib import Path
from random import Random
import argparse
import heapq
import json
import subprocess


NAMES = ('pairs', 'bitmap', 'readings', 'network', 'categories', 'flows', 'routes')


def examples(name, r, i):
    if name == 'pairs':
        pool = [0, 1, 2, 65536, 2**32, 2**64 - 1] + [r.randrange(80) for _ in range(i)]
        pairs = [(r.choice(pool), r.choice(pool)) for _ in range(4+i)]
        pairs += [(v,u) for u,v in pairs[:3]] + pairs[:2]
        r.shuffle(pairs)
        unique = set(pairs)
        return [f'{x} {y}' for x,y in pairs], [str(len(unique)), ' '.join(
            f'{x},{y}' for x,y in pairs if (y,x) in unique)]
    if name == 'bitmap':
        flags = [r.choice(['on','off']) for _ in range(3*i+1)]
        probes = [r.randint(1,len(flags)) for _ in range(50)] + [1, len(flags)]
        return [' '.join(flags), ' '.join(map(str,probes))], [','.join(
            str(j) for j in probes if flags[j-1]=='on')]
    if name == 'readings':
        rows = [''.join(r.choices('abcd',k=r.randrange(4,400))) for _ in range(1+i%9)]
        return rows, [','.join(str(sum(x!=y for x,y in zip(s[::3],s[3::3]))) for s in rows)]
    if name == 'network':
        labels = [1] + r.sample(range(2, 1000000 if i%2 else 512), i+6)
        # Stars, paths, cycles, repeated and reversed links, separate components.
        edges = [(labels[-1], labels[-2])]
        for j in range(1,len(labels)-2):
            edges.append((labels[0 if i%3==0 else j-1],labels[j]))
        if i%3==2:
            edges.extend(tuple(r.sample(labels[:-2], 2)) for _ in range(2*i+1))
        edges.extend([(y,x) for x,y in edges[::3]] + edges[1::3])
        r.shuffle(edges)
        neighbors = defaultdict(set)
        records = defaultdict(list)
        for u,v in edges:
            neighbors[u].add(v)
            neighbors[v].add(u)
            records[u].append(v)
        dist = {1:0}
        q = deque([1])
        while q:
            u = q.popleft()
            for v in neighbors[u]-dist.keys():
                dist[v] = dist[u]+1
                q.append(v)
        return [f'{u}-'+','.join(map(str,vs)) for u,vs in records.items()], [
            ','.join(f'{v}={d}' for v,d in sorted(dist.items()))]
    if name == 'categories':
        # Powers of two keep the expected means exactly representable.
        groups = {f'b{j}': [r.randint(-999,999)/4 for _ in range(2**(j%5))]
                  for j in range(1+i)}
        data = [(key,x) for key,xs in groups.items() for x in xs]
        r.shuffle(data)
        return [f'{key} {x}' for key,x in data], [','.join(
            f'{sum(groups[key])/len(groups[key]):.6f}' for key,x in data)]
    if name == 'flows':
        potential = {'gnd':0, **{f'n{j}':(j+1)*1.25 for j in range(i+1)}}
        vertices = list(potential)
        edges = [(vertices[j], r.choice(vertices[:j])) for j in range(1,len(vertices))]
        edges.extend(tuple(r.sample(vertices,2)) for _ in range(i+4))
        r.shuffle(edges)
        delta = [potential[u]-potential[v] for u,v in edges]
        return [f'{u} {v} {d}' for (u,v),d in zip(edges,delta)], [
            ','.join(f'{d:.5f}' for d in delta)]
    if name != 'routes':
        raise ValueError(name)
    n = 4+2*i
    edges = [(1,2,0),(2,1,99)]
    edges += [(*r.sample(range(1,n + int(i%2)),2), r.randrange(18)) for _ in range(n*2)]
    r.shuffle(edges)
    graph = defaultdict(list)
    for u,v,w in edges:
        graph[u].append((v,w))
        graph[v].append((u,w))
    dist = [2**63-1]*(n+1)
    dist[1] = 0
    queue = [(0,1)]
    while queue:
        d,u = heapq.heappop(queue)
        if d != dist[u]:
            continue
        for v,w in graph[u]:
            if d+w < dist[v]:
                dist[v] = d+w
                heapq.heappush(queue,(d+w,v))
    return [str(n)]+[f'{u} {v} {w}' for u,v,w in edges], [','.join(map(str,dist[1:]))]


def verify(name, exe, cases):
    if cases < 1:
        raise ValueError('at least one case is required')
    digest = sha256(exe.read_bytes()).hexdigest()
    for i in range(cases):
        rows,expected = examples(name,Random(2026121500+i),i)
        data = ('\n'.join(rows)+'\n').encode()
        result = subprocess.run([exe],input=data,timeout=10,capture_output=True)
        want = ('\n'.join(expected)+'\n').encode()
        if (result.returncode, result.stderr, result.stdout) != (0,b'',want):
            raise ValueError((name,i,want[:160],result.stdout[:160],result.stderr[:160]))
    if sha256(exe.read_bytes()).hexdigest()!=digest:
        raise ValueError('image changed')
    print(json.dumps(dict(name=name,cases=cases,exe=digest)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--cases',type=int,default=32)
    args=p.parse_args()
    for name in NAMES:
        verify(name,(args.directory/name).resolve(),args.cases)
