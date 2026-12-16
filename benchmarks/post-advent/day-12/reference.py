"""Check Day 12 by proving the four-door reduction and measuring each room."""

from collections import deque
from heapq import heappop, heappush
from pathlib import Path
import re
import sys

directions = ((-1,0),(0,1),(1,0),(0,-1))
def midpoints(n):
    return ((0,n//2),(n//2,n-1),(n-1,n//2),(n//2,0))

def solve(path):
    blocks = re.split(r'^Room "(.)":\s*',Path(path).read_text(),flags=re.M)
    rooms={}
    for name, chars in zip(blocks[1::2],blocks[2::2]):
        lines=chars.split()
        n=len(lines[0])
        rooms[name]=lines[:n],lines[n:]
    edges={}
    for name,(_,floor) in rooms.items():
        n=len(floor)
        doors=midpoints(n)
        opened={(y,x) for y in range(n) for x in range(n) if floor[y][x]=='.'
                and (y in (0,n-1) or x in (0,n-1))}
        assert opened==set(doors), (name,opened)
        paths={}
        for i,start in enumerate(doors):
            d={start:0}
            q=deque([start])
            while q:
                y,x=q.popleft()
                for dy,dx in directions:
                    nxt=y+dy,x+dx
                    if 0<=nxt[0]<n and 0<=nxt[1]<n and floor[nxt[0]][nxt[1]]=='.' and nxt not in d:
                        d[nxt]=d[y,x]+1
                        q.append(nxt)
            paths.update({(i,j):d[end] for j,end in enumerate(doors) if j>i and end in d})
        edges[name]=paths
    first_fail=None
    for level in range(1,10):
        result={}
        for name,(tiles,_) in rooms.items():
            n=len(tiles)
            adj=[[] for _ in range(4*n*n)]
            def join(a,b,w):
                adj[a].append((b,w));adj[b].append((a,w))
            external={}
            for y,row in enumerate(tiles):
                for x,child in enumerate(row):
                    v=4*(y*n+x)
                    for (i,j),w in edges[child].items():join(v+i,v+j,w)
                    for d,(dy,dx) in enumerate(directions):
                        yn,xn=y+dy,x+dx
                        if 0<=yn<n and 0<=xn<n:
                            if d in (1,2):join(v+d,4*(yn*n+xn)+(d+2)%4,1)
                        else:
                            external[v+d]=((y,x)==midpoints(n)[d])
            seen=set()
            for node in external:
                if node in seen:continue
                q=[node]
                seen.add(node)
                for a in q:
                    for b,_ in adj[a]:
                        if b not in seen:
                            seen.add(b)
                            q.append(b)
                connections=[a for a in q if a in external]
                if len(connections)>1 and not all(external[a] for a in connections):
                    first_fail=first_fail or (level,name,len(connections))
            centers=[4*(y*n+x)+d for d,(y,x) in enumerate(midpoints(n))]
            distances={}
            for i,a in enumerate(centers[:-1]):
                q=[(0,a)];d={a:0}
                while q:
                    dist,a=heappop(q)
                    if dist!=d[a]:continue
                    for b,w in adj[a]:
                        nd=dist+w
                        if nd<d.get(b,float('inf')):
                            heappush(q,(nd,b));d[b]=nd
                distances.update({(i,j):d[b] for j,b in enumerate(centers) if j>i and b in d})
            result[name]=distances
        edges=result
    return edges['T'][1,3],first_fail

if __name__ == "__main__":
    for file in sys.argv[1:]:
        distance, exceptional_boundary = solve(file)
        if exceptional_boundary is not None:
            raise ValueError(f"Additional connected doorways at {exceptional_boundary}")
        print(distance)
