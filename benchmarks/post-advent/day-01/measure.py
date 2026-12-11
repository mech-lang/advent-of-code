"""Run the reviewed adapters on identical LF data and time full invocations."""
import argparse
from collections import Counter
from hashlib import sha256
from math import prod
from pathlib import Path
from random import Random
from statistics import median
from subprocess import run, TimeoutExpired
from time import perf_counter_ns
import json, os, re, shutil, sys

ROOT=Path(__file__).resolve().parent
PY=sys.executable
# author, variant, source selector, execution adapter, algorithm, order
ENTRIES=[
 ('hugh_tc','cleaned','github-1','py','hash + sort'),
 ('Ok-Builder-2348','both files','paste-','py','hash + sort'),
 ('seligman99','posted','github-1','py','hash + sort'),
 ('apersonhithere','posted','paste-1','py','hash + sort'),
 ('SU_Locker','posted','inline-1','sh','sort + run counts'),
 ('Mikey_Loboto','both files','github-','ts-files','repeated scan'),
 ('Mech','thin AOT','library-thin','mech','hash + sort'),
 ('Sharparam','posted','inline-1','rb','hash + sort'),
 ('4HbQ','Counter','paste-1','py','hash + sort'),
 ('4HbQ','list.count','paste-2','py','repeated scan','reverse'),
 ('captainAwesomePants','posted','inline-1','py','hash + sort'),
 ('Boojum','posted','inline-1','py','hash + sort'),
 ('jonathan_paulson','posted','github-1','py','hash + sort'),
 ('Remarkable_Ad_6266','posted','inline-1','py','hash + repeated scan'),
 ('hextree','posted','gist-','py','hash + sort'),
 ('futur3_pr3s3nt','posted','inline-1','py','hash + sort'),
 ('l4zyd3v','posted','github-1','py','hash + sort'),
 ('Ok-Bus4754','posted','github-1','py','hash + sort'),
 ('cicadanator','posted','github-1','js','hash + sort'),
 ('Old-Dinner4434','posted','gitlab','ts','hash + sort'),
 ('chickenthechicken','both files','github-','c','dense histogram + select'),
 ('michelkraemer','posted','github-1','rs','sort + run counts'),
 ('maneatingape','posted','github-1','ape','hash + sort'),
 ('WilkoTom','posted','github-1','wilko','hash + sort'),
 ('morgoth1145','original','github-1','morgoth','hash + sort'),
 ('morgoth1145','simplified','github-2','morgoth','hash + sort'),
 ('TiCoinCoin','posted','github-1','petit','hash + sort'),
 ('Rush_Independent','posted','inline-1','nim-inline','hash + sort'),
 ('p88h','prior comparison','day01','nim','dense histogram + scan'),
 ('TerjeWiigMathisen','prior comparison','main','terje','dense histogram + select'),
 ('ednl','prior comparison','01.c','fixed','dense histogram + buckets'),
]
EXCLUSIONS={
 'YenyaKas':('unfinished','Only Part 1 is implemented. Part 2 is a prose edit.'),
 'Kehvarl':('unfinished','The linked paste prints only the least-frequent product.'),
 'TheShirou97':('unfinished','Part 2 requires commenting out a source line.'),
 'Sudowiec':('unfinished','Only one part runs at a time via a source constant.'),
 'NullT3rminated':('unverified','Snippet defines functions but does not invoke them.'),
 'Xeekatar':('runtime_missing','No .NET CLI on this machine.'),
 'damnian':('runtime_missing','No .NET CLI on this machine.'),
 'Downtown-Economics26':('runtime_missing','Excel formulas need a compatible workbook/runtime.'),
 'onrustigescheikundig':('runtime_missing','Needs an R6RS Scheme and the author’s library.'),
 'a_gizmo':('runtime_missing','PowerShell is unavailable.'),
 'POGtastic':('runtime_missing','No F#/.NET CLI on this machine.'),
 'FruitdealerF':('runtime_missing','Author’s Andy C++ compiler was not linked.'),
 'rjray':('runtime_missing','No Clojure CLI on this machine.'),
 'mazedlx':('runtime_missing','No PHP CLI and the snippets assume an existing input variable.'),
 'UseUnlucky3830':('runtime_missing','No Julia CLI on this machine.'),
 'lluque8':('source_missing','Linked Scala source could not be fetched.'),
 'Mikey_Loboto':('source_missing','Links to a directory. File discovery pending.'),
 'abnew123':('runtime_missing','Java runtime is unavailable, and DayTemplate could not be fetched.'),
 'lunar_mycroft':('dependency_missing','Both functions collected. Project types and dependencies still needed.'),
}
def answer(data):
    pairs=Counter(map(int,data.split())).most_common()
    if len(pairs)>3 and (pairs[2][1]==pairs[3][1] or pairs[-3][1]==pairs[-4][1]):
        raise ValueError('fixture ties across a selection boundary')
    return tuple(str(prod(k for k,_ in group)) for group in (pairs[:3],pairs[-3:]))

def capture(cmd, cwd, data):
    env=dict(PATH=os.defpath+':/opt/homebrew/bin', LC_ALL='C', HOME=str(cwd), PYTHONDONTWRITEBYTECODE='1')
    start=perf_counter_ns()
    r=run(cmd,cwd=cwd,input=data,capture_output=True, env=env, timeout=5)
    return r,(perf_counter_ns()-start)/1e6

def values(s, adapter, author):
    if author=='l4zyd3v':
        pattern=r'(?m)^\s*(\d+)\s*$'
    elif author=='seligman99':
        pattern=r'(?m)^\s*(\d+)\s*$'
    elif author=='Ok-Bus4754':
        pattern=r'Result:\s*(\d+)'
    elif adapter=='petit':
        return tuple(s.splitlines()[0:1])
    else:
        pattern=r'(?m)^\s*(?:part\s*[12]\s*[:=]|p[12]\s*:)?\s*(\d+)(?:[ \t]+(\d+))?\s*$'
    return tuple(x for m in re.finditer(pattern,s,re.I) for x in m.groups() if x)

def adapt(w, files, adapter, nim, puzzle):
    p=files[0]
    body=p.read_text()
    def write(name,text):
        (w/name).write_text(text)
    def build(args):
        r=run(args,cwd=w,capture_output=True,text=True,timeout=45)
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[-900:])
    if adapter=='py':
        for f in files: shutil.copyfile(f,w/f.name)
        return [[PY,f.name] for f in files], 'Original script'
    if adapter=='rb':
        write('solve.rb',body.replace('tally[..2]', 'tally[0..2]'))
        return [['/usr/bin/ruby','solve.rb']], 'Equivalent slice spelling for system Ruby'
    if adapter=='sh':
        write('solve.sh',body.replace("cut -f8 -d' '", "awk '{print $NF}'").replace("paste -sd '*'", "paste -sd '*' -"))
        return [['/bin/sh','solve.sh']], 'BSD-compatible count extraction and stdin argument to paste'
    if adapter=='mech':
        return [[str(ROOT/'mech-day1')]], 'Cranelift thin AOT library solution'
    if adapter=='ts-files':
        return [[shutil.which('node'),str(f)] for f in files], 'Original files with Node type stripping'
    if adapter=='morgoth':
        # Replace the online I/O module with an offline input/output adapter.
        (w/'lib').mkdir(exist_ok=True)
        write('lib/aoc.py','import sys\ndef get_input(*args): return sys.stdin.read()\ndef give_answer(*args): print(args[-1])\n')
        write('solution.py',body)
        return [[PY,'solution.py']], 'Offline adapter for Advent input and answer calls'
    if adapter=='petit':
        (w/'py_utils').mkdir(exist_ok=True)
        (w/'inputs').mkdir(exist_ok=True)
        write('py_utils/parsers.py','from types import SimpleNamespace\nimport sys\ndef parse_args(): return SimpleNamespace(part=int(sys.argv[1]))\n')
        write('solve.py',body)
        return [[PY,'solve.py',str(i)] for i in (1,2)], 'Offline argument adapter'
    if adapter in ('js','ts'):
        node=shutil.which('node')
        if not node:
            raise FileNotFoundError('node')
        write('solve.'+('ts' if adapter=='ts' else 'mjs'),body)
        if adapter=='js':
            write('main.mjs',"import fs from 'node:fs';import {run} from './solve.mjs';const {part1,part2}=run(fs.readFileSync(0,'utf8').trimEnd().split('\\n'));console.log(part1);console.log(part2);")
        else:
            write('main.mjs',"import fs from 'node:fs';import {Day01Year2026} from './solve.ts';const x=new Day01Year2026();const s=fs.readFileSync(0,'utf8').trimEnd();console.log(x.first(s));console.log(x.second(s));")
        return [[node,'main.mjs']], 'Local stdin and result adapter'
    if adapter in ('nim','nim-inline'):
        if not nim or not Path(nim).is_file():
            raise FileNotFoundError('Nim')
        if adapter=='nim':
            write('common.nim','import std/[strutils, math]\nexport strutils, math\n')
            write('solver.nim',body)
            write('main.nim','import solver\nlet d = parse(stdin.readAll())\necho part1(d)\necho part2(d)\n')
        else:
            write('main.nim','import std/[tables, strutils, sequtils]\ntype AOCSolution[A,B] = tuple[part1:A,part2:B]\n'+body+'\nlet ans = solve(stdin.readAll().strip())\necho ans.part1\necho ans.part2\n')
        build([nim,'c','-d:release','--hints:off','--nimcache:'+str(w/'nimcache'),'-o:solver','main.nim'])
        return [[str(w/'solver')]], 'Local stdin adapter and standard-library imports'
    if adapter in ('c','fixed'):
        if adapter=='fixed':
            if len(puzzle.splitlines())!=1990:
                raise ValueError('Input-specific fixed 1990-line build differs from shared 2012-line input')
        commands=[]
        for i,f in enumerate(files):
            exe=w/f'c{i}'
            build(['/usr/bin/clang','-std=gnu17','-O3','-mcpu=apple-m1',str(f),'-o',str(exe)])
            commands.append([str(exe)])
        return commands,'Original source with Clang -O3'
    if adapter in ('rs','ape','wilko','terje'):
        note='Original source with rustc -O'
        if adapter=='ape':
            for n,f in [('hash',ROOT/'hash'),('parse',ROOT/'sources/prior-parse--parse.rs'),
                        ('integer',ROOT/'sources/prior-int--integer.rs')]:
                (w/'util').mkdir(exist_ok=True)
                write('util/'+n+'.rs',f.read_text())
            write('solver.rs',body)
            body='mod util { pub mod hash; pub mod parse; pub mod integer; } mod solver; use std::io::Read;\nfn main(){let mut s=String::new();std::io::stdin().read_to_string(&mut s).unwrap();let p=solver::parse(&s);println!("{}\\n{}",solver::part1(&p),solver::part2(&p));}\n'
            note='Local stdin adapter with upstream utility files'
        if adapter=='wilko':
            body=body.replace('use aochelpers::get_daily_input;','').replace('get_daily_input(1,2026)?','std::fs::read_to_string("input.txt")?')
            note='Replace online input fetch with local file read'
        if adapter=='terje':
            body=re.sub(r'^use devtimer::.*\n','',body[:body.index('fn p1k')],flags=re.M)
            body+='\nfn main(){let s=fs::read_to_string("input.txt").unwrap();let (a,b)=process(&s);println!("{a}\\n{b}");}\n'
            note='Local one-shot runner for the submitted fixed-width solver'
        write('main.rs',body)
        build([shutil.which('rustc') or 'rustc','--edition=2024','-O','-C','target-cpu=native','main.rs','-o','solver'])
        return [[str(w/'solver')]],note
    raise ValueError(adapter)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path)
    ap.add_argument('example',type=Path)
    ap.add_argument('--nim')
    ap.add_argument('--rounds',type=int,default=21)
    args=ap.parse_args()
    data={name:b''.join(s+b'\n' for s in f.read_bytes().split()) for name,f in [('puzzle',args.input),('example',args.example)]}
    expected={k:answer(v) for k,v in data.items()}
    inventory=json.loads((ROOT/'inventory.json').read_text())
    authors={x['author']:x for x in inventory['comments'] if x['author']}
    authors.update({name:next(x for x in inventory['prior_controls'] if x['id']==key)
                    for name,key in [('p88h','prior-nim'),('ednl','prior-ednl'),('TerjeWiigMathisen','prior-terje')]})
    f=ROOT/'sources/local-mech--library-thin.mec'
    b=(ROOT/'local-mech').read_bytes(); f.write_bytes(b)
    authors['Mech']=dict(id='local-mech',language='Mech',files=[dict(name=f.name,nonblank_loc=len([s for s in b.splitlines() if s.strip()]),bytes=len(b))])
    rows=[]; jobs=[]
    work=ROOT/'runs'
    work.mkdir(exist_ok=True)
    for i,(author,variant,select,adapter,algorithm,*order) in enumerate(ENTRIES):
        a=authors[author]
        files=[f for f in a['files'] if f['name'].split('--',1)[-1].startswith(select)]
        if not files:
            continue
        r=dict(author=author,variant=variant,id=a['id'],language=a['language'],algorithm=algorithm,
               sources=[f['name'] for f in files], loc=sum(f['nonblank_loc'] for f in files),
               bytes=sum(f['bytes'] for f in files), samples_ms={k:[] for k in data})
        rows.append(r)
        w=work/str(i)
        w.mkdir(exist_ok=True)
        paths=[ROOT/'sources'/f['name'] for f in files]
        try:
            if adapter=='terje' and not all(len(s)==3 for s in data['example'].splitlines()):
                # Test the original sample as well and record the domain restriction.
                r['example_note']='Posted solver assumes three-digit IDs. The published example has two-digit IDs.'
            cmds,note=adapt(w,paths,adapter,args.nim,data['puzzle'])
            r.update(invocations=len(cmds),adapter=note,validation={})
            def execute(payload, cmds=cmds, w=w, adapter=adapter, author=author, order=order):
                t=0; out=()
                for cmd in cmds:
                    p,elapsed=capture(cmd,w,payload)
                    if p.returncode or p.stderr:
                        raise RuntimeError((p.stderr or p.stdout).decode(errors='replace').strip()[-400:] or f"exit {p.returncode}")
                    out+=values(p.stdout.decode(),adapter,author)
                    t+=elapsed
                return (out[::-1] if order else out),t
            def setup(payload, w=w, adapter=adapter):
                for filename in ('input','input.txt','2026_01.txt','1.in','in.txt','in_d01','2026 input'):
                    (w/filename).write_bytes(payload)
                if adapter=='petit':
                    (w/'inputs/solve.txt').write_bytes(payload)
            for k in ('example','puzzle'):
                # Never feed a two-digit fixture to a fixed-width parser.
                if k=='example' and adapter=='terje':
                    r['validation'][k]='outside source domain'
                    continue
                setup(data[k])
                try:
                    observed,_=execute(data[k])
                    r['validation'][k]='pass' if observed==expected[k] else f'expected {expected[k]}, got {observed}'
                except (RuntimeError,TimeoutExpired) as e:
                    r['validation'][k]=str(e)
            r['status']='verified' if all(v=='pass' for v in r['validation'].values()) else 'validation_failed'
            if r['status']=='verified':
                jobs.append((r,execute,setup))
        except (RuntimeError,ValueError,OSError,TimeoutExpired) as e:
            r.update(status='input_specific' if adapter=='fixed' else 'build_or_runtime_missing',reason=str(e))
        print(author,variant,r['status'],r.get('validation',r.get('reason','')),flush=True)
    rng=Random(20261201)
    for k,payload in data.items():
        for _,_,setup in jobs:
            setup(payload)
        for i in range(-2,args.rounds):
            for r,execute,_ in rng.sample(jobs,len(jobs)):
                observed,t=execute(payload)
                if observed!=expected[k]:
                    raise RuntimeError((r['author'],k,observed,expected[k]))
                if i>=0:
                    r['samples_ms'][k].append(round(t,6))
    for r in rows:
        if r['status']=='verified':
            r['median_ms']={k:median(v) for k,v in r['samples_ms'].items()}
    indexed={r['author'] for r in rows}
    for name,a in authors.items():
        if name not in indexed:
            status,reason=EXCLUSIONS.get(name,('source_missing','No recovered executable source for this post.'))
            rows.append(dict(author=name,variant='posted',id=a['id'],language=a['language'],status=status,reason=reason,
                             sources=[f['name'] for f in a['files']]))
    # Preserve the original paste separately from the later finished revision.
    rows.append(dict(author='hugh_tc',variant='original paste',id=authors['hugh_tc']['id'],
                     language='Python',status='unfinished',reason='Prints frequency lists and requires manual multiplication.',
                     sources=[f['name'] for f in authors['hugh_tc']['files'] if f['origin']=='paste']))
    for r in rows:
        if r['author']=='Sharparam' and r['status']=='validation_failed':
            r.update(status='runtime_missing',reason='System Ruby lacks Array#tally.')
    output=dict(rounds=args.rounds, window='launch to exit', host=os.uname().sysname+' '+os.uname().release+' '+os.uname().machine,
        inputs={k:dict(bytes=len(v),sha256=sha256(v).hexdigest(),count=len(v.splitlines()),answers=expected[k]) for k,v in data.items()}, variants=rows)
    (ROOT/'timings.json').write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':
    main()
