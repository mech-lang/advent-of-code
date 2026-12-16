"""Recheck strict answers against the independent generators from the daily review."""
import hashlib,sys,random,subprocess as sp,json,math
from pathlib import Path
from collections import Counter
import os
from collections import deque
def inventory(r,i):
    ids=r.sample(range(1,80000),r.randint(6,65))
    values=ids+r.choices(ids,k=r.randint(0,120))
    r.shuffle(values)
    order=sorted(ids,key=lambda k:(-values.count(k),k))
    return '\n'.join(str(v).zfill(i%9) for v in values),(math.prod(order[:3]),math.prod(order[-3:]))

def colors(r,i):
    wheel='roygbv'
    data=r.choices(r.sample(wheel,1+i%6),k=r.randint(2,127))
    def cost(part):
        pos=0
        pending=Counter(data)
        for c in data:
            options=[x for x in range(pos+1,pos+7)if (wheel[x%6]==c if part==1 else pending[wheel[x%6]]>0)]
            pos=options[-1]
            pending[wheel[pos%6]]-=1
        return pos
    return ''.join(data),(cost(1),cost(2))

def microwave(r,i):
    a,b,c=r.sample(range(1,10),3)
    m=r.randint(2,8)
    div=r.randint(2,7)
    x,y=r.sample('0123456789',2)
    ops={str(d):lambda n,d=d:10*n+d for d in (a,b,c)}
    ops.update({f'*{m}':lambda n:m*n,f'/{div}':lambda n:n//div,
                x+'->'+y:lambda n:int(str(n).replace(x,y)),'oct':lambda n:int(f'{n:o}'),'bksp':lambda n:n//10})
    keys=r.sample(list(ops),k=5+i%4)
    seen={0};todo={0}
    for j in range(10001):
        if j==3:short=sum(seen)
        if not todo and j>=3:break
        todo={z for n in todo for k in keys if (z:=ops[k](n))<10000}-seen
        seen|=todo
    return ' '.join('['+k+']'for k in keys),(short,sum(seen))

def grid(r,i):
    n=[47,49,51,53][i%4]
    x,y=r.randint(15,25),r.randint(17,29)
    board=[(x+j,y+k)for j in range(n)for k in range(n)]
    labels=[(47,30),(29,59),(56,35)]
    other=sorted(set(board)-set(labels))
    r.shuffle(other)
    positions=labels+other
    tag={p:j+1 for j,p in enumerate(positions)}
    edges={}
    for p,q in board:
        for neighbor in [(p+1,q),(p,q+1)]:
            if neighbor in tag:
                a,b=tag[p,q],tag[neighbor]
                if r.getrandbits(1):a,b=b,a
                edges.setdefault(a,[]).append(b)
    lines=[str(a)+'-'+','.join(map(str,b))for a,b in edges.items()]
    r.shuffle(lines)
    return '\n'.join(lines),(tag[x+n//2,y+n//2],'%d,%d'%positions[2025])

def places(r,i):
    x,y=r.randint(800,18000),r.randint(800,18000)
    dx,dy=r.randint(-150,150),r.randint(-150,150)
    a,b=x+2*dx,y+2*dy
    d,e=r.randint(-100,100),r.randint(-100,100)
    lines=[f'A is at {x},{y}',f'B is {2*dx:+},{2*dy:+} from A','SHOVEL is between A and B']
    if i%2:
        lines += [f'C is at {a+3*d},{b+3*e}','D is between B and X','X is between D and C']
        result=(a+2*d,b+2*e)
    else:
        lines += [f'C is {d:+},{e:+} from B',f'X is {-dy:+},{dx:+} from C']
        result=(a+d-dy,b+e+dx)
    r.shuffle(lines)
    return '\n'.join(lines),(f'{x+dx},{y+dy}','%d,%d'%result)

def password(r,i):
    seed=''.join(r.choices('xyzabcde',k=r.randint(3,11)))
    step=r.randint(3,115)
    start=len(seed)+step*(step+1)//2+(i%3)-1
    length=r.randint(1,42)
    text=seed
    j=1
    while len(text)<start+length:
        text+=text[j-1:2*j-1][::-1];j+=1
    def letter(idx):
        while idx>len(seed):
            lo,hi=0,idx
            while hi-lo>1:
                mid=(lo+hi)//2
                if len(seed)+mid*(mid+1)//2>=idx:hi=mid
                else:lo=mid
            idx=2*hi-(idx-len(seed)-lo*hi//2)
        return seed[idx-1]
    return f'Seed: {seed}\nPassword start: {start}\nPassword length: {length}',(text[start-1:start-1+length],''.join(letter(start+j+10**14)for j in range(length)))

def robots(r,i):
    def region(num):
        width=5*num+1
        allowed={(x,y) for x in range(width)for y in range(1,5) if x%5 and r.random()>.14}
        starts=tuple(r.choice(sorted(p for p in allowed if p[0]//5==j))for j in range(num))
        def move(state,step):
            dx,dy=step
            return tuple(q if (q:=(x+dx,y+dy))in allowed else (x,y)for x,y in state)
        steps=[(-1,0),(1,0),(0,-1),(0,1)]
        goals=starts
        for _ in range(150):
            goals=move(goals,r.choice(steps))
            if not set(goals)&set(starts) and r.random()<0.14:break
        if set(goals)&set(starts):return region(num)
        def distance(start,end):
            frontier={start}
            seen=set(frontier)
            for length in range(500):
                if end in frontier:return length
                frontier={move(s,d)for s in frontier for d in steps}-seen
                seen|=frontier
            raise ValueError('unreachable')
        row=lambda y:''.join('@' if (x,y)in starts else 'S' if (x,y)in goals else '.' if (x,y)in allowed else '#'for x in range(width))
        return '\n'.join(row(y)for y in range(6)),sum(distance((s,),(g,))for s,g in zip(starts,goals)),distance(starts,goals)
    boards=[region(2+(i%2))for _ in range(1+i%3)]
    return '\n\n'.join(b[0]for b in boards),tuple(math.prod(b[k]for b in boards)for k in (1,2))

seed=100341
def trials(r,i):
    values=r.sample(range(1,50000),r.randrange(128,1301))
    ids=[v for v in values for _ in range(r.randrange(1,[5,31,70][i%3]))]
    r.shuffle(ids)
    c=Counter(ids)
    order=sorted(values,key=lambda k:(-c[k],k))
    lines=[str(v).zfill(i%10)for v in ids]
    if i%2:lines[3:3]=['+9','-2','18500000000000000000','', 'a7', 'π']
    return '\n'.join(lines),(math.prod(order[:3]),math.prod(order[-3:]))
def run(path,day,fn,count):
    digest=lambda b:hashlib.sha256(b).hexdigest()
    exe=digest(path.read_bytes())
    r=random.Random(seed+day)
    cases=[]
    for i in range(count):
        text,answers=fn(r,i)
        if i%4==1:text=text.replace('\n','\r\n')
        data=(text+['','\r\n','\n',''][i%4]).encode()
        expected=('\n'.join(map(str,answers))+'\n').encode()
        p=sp.run([path],input=data,capture_output=True,timeout=10)
        if (p.returncode,p.stdout,p.stderr)!=(0,expected,b''):
            raise ValueError((fn.__name__,i,p.returncode,expected[:80],p.stdout[:80],p.stderr[:120]))
        cases.append([digest(data),digest(expected)])
    if digest(path.read_bytes())!=exe:raise ValueError('replaced exe')
    print(json.dumps(dict(day=day,check=fn.__name__,count=count,exe=exe,seed=seed+day,ordered_sha256=digest(json.dumps(cases).encode()))),flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);suffix=sys.argv[2] if len(sys.argv)>2 else 'final'
    for d,fn in [(1,inventory),(1,trials),(2,colors),(5,microwave),(6,grid),(7,places),(8,password),(10,robots)]:
        run(out/f'm{d}-{suffix}',d,fn,40)
