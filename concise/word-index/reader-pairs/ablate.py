"""Development-only attribution with the four instrumented reader variants."""
from pathlib import Path
import random,sys
import trace_pairs as t

def order():
    rng=random.Random(2026122020)
    keys=[(d,m) for d in t.DAYS for m in ('launch','resident')]
    for i in range(-4,t.N,4):
        orders={k:rng.sample(list(t.APPS),4) for k in keys}
        for side in range(4):
            rng.shuffle(keys)
            for j,(d,w) in enumerate(keys):
                names=orders[d,w]
                for pos,a in enumerate(names[side:]+names[:side]):
                    yield i+side,j*4+pos,d+'-'+a,w

def build(apps,dev,private,work):
    variants=[]
    tmp=work.with_name(work.name+'-hosts')
    for arm,values in t.APPS.items():
        p=tmp/arm/'thin-runtime'
        p.mkdir(parents=True)
        for k,kind in [('01-short','small'),('08-short','line_small')]:
            obj=dev/arm/k/'host.o'
            t.require(t.pt.file_digest(obj)==values[k]['prebuilt_host_sha256'],'changed host')
            (p.parent/('thin-'+kind+'.o')).symlink_to(obj)
        variants.append((arm,p,dev/arm))
    t.prepare(apps,None,None,private,work,variants)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    t.APPS=t.read(t.HERE/'screen-3/images.json')
    t.order=order
    contrasts=[('base','cold'),('base','scan'),('cold','boundary'),('scan','boundary'),('base','boundary')]
    {'prepare':build,'run':t.collect,'report':lambda p:t.report(p,contrasts)}[sys.argv[1]](
        *(Path(a).resolve() for a in sys.argv[2:]))
