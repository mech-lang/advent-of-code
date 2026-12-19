"""Synthetic control. Measure Mach-O layout effects on the same byte-count command."""
from pathlib import Path
import subprocess as sp
import hashlib, sys, csv
from random import Random
from statistics import median
from markers import trace

def build(root):
    root.mkdir(mode=0o700)
    (root/'pad').write_bytes(bytes(49152))
    for width in (0,1,2):
        for bss in (0, 8, 65664):
            wd = root / f'p{width}-b{bss}'
            wd.mkdir()
            extra = []
            if width==1:
                extra.append('-Wl,-sectcreate,__TEXT,__padding,'+str(root/'pad'))
            if bss:
                if width == 2:
                    (wd/'space.s').write_text(f'.data\n.p2align 6\n_test_buffer: .space {bss},1\n.no_dead_strip _test_buffer\n')
                else:
                    (wd/'space.s').write_text(f'.zerofill __DATA,__bss,_test_buffer,{bss},6\n.no_dead_strip _test_buffer\n')
                extra.append(str(wd/'space.s'))
            sp.run(['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
              '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols',
              '-Wl,-e,_trace_main','-O2','count.c','entry.c',*extra,'-o',wd/'traced'],check=True)

def collect(root):
    src=(root/'input').read_bytes()
    expected=f"{len(src)}\n".encode()
    arms=sorted(f.name for f in root.glob('p*-b*') if f.is_dir())
    assert len(arms)==9
    rng=Random(743068)
    images={k:hashlib.sha256((root/k/'traced').read_bytes()).hexdigest() for k in arms}
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('round slot arm image birth spawn entry main after total ticks_user ticks_system pageins instructions cycles'.split())
    for r in range(-4,512,2):
        rng.shuffle(arms)
        for j in range(2):
            for slot,a in enumerate(arms if not j else reversed(arms)):
                times=trace(root/a,'quiet',src,expected)
                w.writerow([r+j,slot,a,images[a],*times[:2],*times[7:11],*times[13:]])
    assert all(hashlib.sha256((root/k/'traced').read_bytes()).hexdigest()==v for k,v in images.items())

def report(file):
    rows=list(csv.DictReader(file.open()))
    assert len(rows)==516*9
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('arm spawn_us before_main_us main_us exit_us total_us offset_us'.split())
    base={int(r['round']):int(r['entry']) for r in rows if r['arm']=='p0-b0'}
    for k in sorted(set(r['arm'] for r in rows)):
        data=[r for r in rows if r['arm']==k and int(r['round'])>=0]
        assert sorted(int(r['round']) for r in data)==list(range(512))
        w.writerow([k,*[round(median(int(r[f]) for r in data)/1000,3)
              for f in ['spawn','entry','main','after','total']],
              round(median(int(r['entry'])-base[int(r['round'])] for r in data)/1000,3)])

if __name__=='__main__':
    dict(build=build,collect=collect,report=report)[sys.argv[1]](Path(sys.argv[2]))
