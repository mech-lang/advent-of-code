"""Development-only launch timestamps for a copy of one full visit."""
import csv, gzip, json, secrets, shutil, subprocess as sp, sys
from pathlib import Path
from statistics import median

import host_replay as baseline
from host_replay import replay, pt
from field_study import policy, write

HERE = Path(__file__).resolve().parent

def make_trace(src, target, entry):
    target.mkdir()
    for name in ['layout','host.o','app/program.o']:
        (target/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(src/name,target/name)
    flags = ['/usr/bin/cc','-arch','arm64','-mmacosx-version-min=11.0.0',
             '-Wl,-dead_strip,-dead_strip_dylibs,-bind_at_load','-Wl,-x,-S,-no_exported_symbols',
             '-Wl,-sectcreate,__TEXT,__mech_layout,layout','host.o','app/program.o']
    def link(extra, result):
        sp.run(flags+extra+['-o',result], cwd=target, env={'PATH':'/usr/bin:/bin','TMPDIR':str(target)},
               check=True)
        (target/result).chmod(0o555)
    link([], 'linked')
    pt.require(pt.file_digest(target/'linked') == pt.file_digest(src/'solver'), 'unmatched baseline')
    link(['-O2','-Wl,-e,_trace_main',entry], 'traced')


def trace_script(raw):
    changes = [
        ('        require(image(p.pid) == path,', '        spawned = time.perf_counter_ns()\n        require(image(p.pid) == path,'),
        ('out_hash = validate(output, p.stderr.read(), status, oracle)', '''err = p.stderr.read()
        child = []
        if case.get('entry_marks'):
            import struct
            require(len(err) == 64, 'missing diagnostic timestamps')
            birth, enter, leave, *details = struct.unpack('<8Q',err)
            require(begin <= birth <= enter <= leave <= end, 'inconsistent timestamps')
            child = [birth-begin, enter-begin, leave-begin, *details]
            err = b''
        out_hash = validate(output, err, status, oracle)'''),
        ('return ns, out_hash','return ns, out_hash, [spawned-begin,t0-begin,trace.done[trace.count-1]-begin,end-begin,*child]'),
        ('ns, output = measure(', 'ns, output, ticks = measure('),
        ('json.dumps(record(pin, event, seal(case), ns, output),','json.dumps([record(pin, event, seal(case), ns, output), ticks],')]
    for old, new in changes:
        pt.require(raw.count(old)==1, 'unexpected collector')
        raw = raw.replace(old,new)
    return raw


def stage(root,links,visit):
    pt.require(root.is_relative_to('/private/tmp') and not root.exists(),'need new scratch')
    baseline.use_host_build()
    p = dict(replay.schedule(Path(baseline.__file__).parent))['00-original']
    pt.require(pt.seal(p)==pt.seal(json.loads((visit/'plan.json').read_bytes())),'different visit')
    root.mkdir(mode=0o700)
    private = root/'private'
    wd = private/'trial'
    shutil.copytree(visit, wd, symlinks=True)
    policy(private)
    for tool, sha in p['tools'].items():
        pt.require(pt.file_digest(wd/tool) == sha,'wrong tool')
    for key, case in p['cases'].items():
        if (case.get("build") or {}).get("prebuilt_host_sha256") != baseline.NEW:continue
        source = links/key
        pt.require(pt.file_digest(source/'host.o')==baseline.NEW and
                   pt.file_digest(source/'solver')==case['exe'],'different host')
        side = root/key
        make_trace(source, side, HERE/'entry.c')
        # Replace only the fresh private copy.
        (wd/key/'solver').chmod(0o755)
        shutil.copy(side/'traced', wd/key/'solver')
        image = pt.file_digest(wd/key/'solver')
        case.update(exe=image,entry_marks=True,build=dict(case['build'],exe=image))
    pt.require(sum(bool(v.get('entry_marks')) for v in p['cases'].values())==5,'trace inventory')
    path=wd/'collect.py'
    path.write_text(trace_script(path.read_text()))
    p.update(study='instrumented entry diagnostic',run_id=secrets.token_hex(16),checks=None,
             entry_source=pt.file_digest(HERE/'entry.c'),tools=dict(p['tools'],**{'collect.py':pt.file_digest(path)}))
    write(wd/'plan.json',p)
    write(root/'plan.json',p)


def collect(root):
    p=json.loads((root/'plan.json').read_bytes())
    with (root/'events.ndjson').open('xb') as f:
        sp.run(['/usr/bin/sandbox-exec','-f','../case.sb',sys.executable,'-B','collect.py',pt.seal(p)],
                cwd=root/'private/trial',check=True,stdout=f)


def report(root):
    p=json.loads((root/'plan.json').read_bytes())
    with gzip.open(root/'events.ndjson.gz','rt') as f:
        observations = [json.loads(line) for line in f]
    pt.verify_samples(p,[sample for sample,_ in observations],pt.seal(p))
    rows={}
    for (event,_,ns,*_),t in observations:
        round_,day,window,index,key=event
        pt.require(ns==(t[3] if window=='launch' else t[2]-t[1]),'bad time')
        if round_<0 or window!='launch':continue
        pts = [t[0],t[1],t[2],t[3]]
        if p['cases'][key].get('entry_marks'):
            pt.require(len(t)==12 and 0<=t[4]<=t[5]<=t[6]<=t[3],'invalid entry')
            pts.extend([t[4],t[5]-t[4],t[5],t[5]-t[0],t[6]-t[5],t[3]-t[6],*t[7:]])
        rows.setdefault(key,{})[round_] = (index,pts)
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('key order n spawn_us sent_us answer_us total_us birth_us birth_to_entry_us before_main_us entry_minus_spawn_us main_us after_main_us user_ticks system_ticks pageins instructions cycles'.split())
    for key, r in sorted(rows.items()):
        if not p['cases'][key].get('entry_marks') and key!='p01':continue
        for order in ['both','mech_first','c_first'] if key in ('01-short','p01') else ['both']:
            obs=[v for i,(_,v) in r.items() if order=='both' or
                 (rows['01-short'][i][0]<rows['p01'][i][0])==(order=='mech_first')]
            w.writerow([key,order,len(obs),*[round(median(c)/1000,3) if j<10 else median(c)
                         for j,c in enumerate(zip(*obs,strict=True))]])


if __name__=='__main__':
    action, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    if action=='stage':stage(folder,*(Path(s).resolve() for s in sys.argv[3:]))
    elif action=='run':collect(folder)
    elif action=='report':report(folder)
    else:raise ValueError(action)
