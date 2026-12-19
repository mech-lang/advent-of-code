"""Diagnostic only, measure intervals in real stdin commands without touching submitted programs."""
from variants import *
import csv, time, random, struct
from statistics import median

def mark(s,arm,kind):
    if arm=='base': return s
    p=host.host/'src'/(kind+'.rs')
    main=p.read_text()
    main=main.replace('    if let Some(error) = ctx.error.take() {','    process::phase(7);\n    if let Some(error) = ctx.error.take() {')
    main=main.replace('    ctx.input = Some(input);\n    input','    ctx.input = Some(input);\n    process::phase(5);\n    input')
    main=main.replace('    ctx.pending_lines.push(OutputLine::Word(word));','    process::phase(6);\n    ctx.pending_lines.push(OutputLine::Word(word));')
    p.write_text(main)
    s=s.replace('const STDIN:', '''use core::sync::atomic::{AtomicU64, Ordering};
static STAMPS: [AtomicU64; 10] = [const { AtomicU64::new(0) }; 10];
pub(super) fn phase(i: usize) {
    unsafe extern "C" { fn clock_gettime_nsec_np(clock: libc::clockid_t) -> u64; }
    let t = unsafe { clock_gettime_nsec_np(libc::CLOCK_UPTIME_RAW) };
    STAMPS[i].store(t, Ordering::Relaxed);
}

const STDIN:''')
    s=s.replace('        // Match Rust','        super::phase(0);\n        // Match Rust')
    s=s.replace('        super::run().into()', '''        {
            super::phase(1);
            let rc = super::run().into();
            super::phase(9);
            let mut a = [0u64;10];
            for (i,s) in super::STAMPS.iter().enumerate() {
                a[i] = s.load(super::Ordering::Relaxed);
            }
            if unsafe {libc::write(2, a.as_ptr().cast(), 80)} != 80 {return 125;}
            rc
        }''')
    s=s.replace('            let read = unsafe { libc::read','            if super::STAMPS[3].load(super::Ordering::Relaxed)==0 {super::phase(2);}\n            let read = unsafe { libc::read')
    s=s.replace('            if read >= 0 {','            if read >= 0 {\n                super::phase(if read==0 {4} else {3});')
    s=s.replace('            let size = unsafe { libc::write(fd,','            super::phase(8);\n            let size = unsafe { libc::write(fd,')
    return s

def run(folder,fixtures):
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TMPDIR':'.','HOME':'.'}
    names=sorted(p.name for p in folder.iterdir() if p.is_dir())
    rng=random.Random(65197)
    table=csv.writer(sys.stdout,lineterminator='\n')
    table.writerow(['day','round','image','input','expected','output']+[str(j) for j in range(10)])
    for j in range(-4,256):
        rng.shuffle(names)
        for name in names:
            wd=folder/name
            data=fixtures/'input'/str(int(name[:2]))
            answer=fixtures/'answers'/name
            p=sp.run(['./solver'],cwd=wd,env=env,input=data.read_bytes(),capture_output=True,start_new_session=True,check=True,timeout=4)
            assert p.stdout==answer.read_bytes()
            table.writerow([name,j,sha(wd/'solver'),sha(data),sha(answer),hashlib.sha256(p.stdout).hexdigest(),*struct.unpack('<10Q',p.stderr)])

def report(file):
    data=list(csv.DictReader(file.open()))
    for name in sorted(set(r['day'] for r in data)):
        rows=[[int(r[str(i)]) for i in range(10)] for r in data if r['day']==name and int(r['round'])>=0]
        assert len(rows)==256
        fields=[(0,1),(1,2),(2,3),(3,4),(4,5),(5,7),(7,8),(8,9),(0,9)]
        print(name,*(round(median(r[b]-r[a] for r in rows)) for a,b in fields))

if __name__=='__main__':
    action=sys.argv[1]
    args=[Path(p).resolve() for p in sys.argv[2:]]
    if action=='build':
        compile_group(*args,['base','trace'],['small','line_small','stack'],mark)
    elif action=='run':run(*args)
    elif action=='report':report(*args)
