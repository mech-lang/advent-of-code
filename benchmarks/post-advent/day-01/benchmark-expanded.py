"""Verify Day 1 source candidates and benchmark verified pairs under one launcher."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import prod
from pathlib import Path
from random import Random
from statistics import median
from subprocess import Popen, TimeoutExpired, DEVNULL
from time import perf_counter_ns
import argparse, ast, json, os, re, resource, shutil, signal, sys

BASE=Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
from submission_reviews import load_reviews, reviewed_submissions
WORK=BASE/'execution'
SOURCE=BASE/'sources'
SUPPORTED={
 'Python':{'py'}, 'JavaScript':{'js','mjs','cjs'}, 'TypeScript':{'ts','mts','cts'},
 'Rust':{'rs'}, 'C':{'c'}, 'C++':{'cpp','cxx','cc'}, 'Bash':{'sh'}, 'Shell':{'sh'},
 'Lua':{'lua'}, 'Perl':{'pl','sh'}, 'Ruby':{'rb'}, 'Julia':{'jl'}, 'Swift':{'swift'},
 'Fortran':{'f','f90','f95'}, 'SQL':{'sql'}, 'Nim':{'nim'}, 'Haskell':{'hs'},
 'awk':{'awk','sh'}, 'dc':{'dc','sh'}, 'Go':{'go'}, 'C#':{'cs'}, 'F#':{'fs','fsx'},
}
RUNNERS={
  'Python':[sys.executable], 'JavaScript':['node'], 'TypeScript':['node'],
  'Bash':['/bin/sh'], 'Shell':['/bin/sh'],'Lua':['lua'],'Perl':['/usr/bin/perl','-E'],
  'awk':['/usr/bin/awk','-f'], 'dc':['/bin/sh'],
  'Ruby':['/usr/bin/ruby'],'Julia':['julia','--startup-file=no','--history-file=no'],
}
COMPILED={
 'Rust':['rustc','--edition=2024','-O','-C','target-cpu=native'],
 'C':['clang','-O3','-std=gnu17','-mcpu=apple-m1'],
 'C++':['clang++','-O3','-std=c++2b','-mcpu=apple-m1'],
 'Swift':['swiftc','-O'],'Fortran':['gfortran','-O3'],
 'Go':['go','build','-buildvcs=false'],
}
SAFE_MODULES=set('collections math sys os re pathlib time functools itertools operator typing dataclasses array heapq argparse fileinput string io statistics pprint bisect json enum copy inspect numbers fractions decimal textwrap'.split())
PART_RE=re.compile(r'(?:part[-_ ]*|(?:^|[-_.])(?:pt|p|q))(1|2|one|two)(?:$|[-_.])',re.I)
DANGEROUS=re.compile(r'(?i)\b(?:curl|wget|password|session[_ ]?cookie|sudo|chmod|ssh|keychain|nsworkspace|dlopen|loadlibrary|ptrace|socket|requests|subprocess|os\.system|rm\s+-rf)\b')
GHC=Path(os.environ.get('AOC_DAY1_GHC',str(BASE/'toolchains'/'ghc'/'bin'/'ghc')))
DOTNET=Path(os.environ['AOC_DAY1_DOTNET']).resolve() if 'AOC_DAY1_DOTNET' in os.environ else None
NIM=Path(os.environ.get('AOC_DAY1_NIM') or shutil.which('nim') or BASE/'toolchains'/'nim'/'bin'/'nim')

def answer(data):
    c=Counter(map(int,data.split()))
    pairs=c.most_common()
    assert len(pairs)>=6 and pairs[2][1]>pairs[3][1] and pairs[-4][1]>pairs[-3][1]
    return tuple(str(prod(n for n,_ in p)) for p in (pairs[:3],pairs[-3:]))

def output_values(s):
    # Parse bare answer lines, two-number tuples and explicitly labelled parts.
    exact=[]; labelled={}
    s=re.sub(r'\x1b\[[0-9;]*m','',s)
    for line in s.splitlines():
        line=line.strip()
        m=re.fullmatch(r'(?:(?:solution for |(?:final )?answer (?:to (?:the )?)?)?part[ _-]*|p|ans(?:wer)?[ _-]*)([12])\s*(?:answer\s*)?(?:[:=]|is)\s*(\d+)',line,re.I)
        if m:
            labelled[int(m[1])]=m[2]
            continue
        word=re.fullmatch(r'(one|two|the three most common values|the three least common values)\s*:\s*(\d+)',line,re.I)
        if word:
            labelled[1 if word[1].lower() in ('one','the three most common values') else 2]=word[2]
            continue
        m=re.fullmatch(r'\[part_([12])\]\s*Result:\s*(\d+)',line,re.I)
        if m:
            labelled[int(m[1])]=m[2]
            continue
        m=re.fullmatch(r'[\[(]?\s*(\d+)\s*(?:(?:[, \t]+)\s*(\d+))?\s*[\])]?',line)
        if m:
            exact.extend(x for x in m.groups() if x)
    return tuple(labelled[k] for k in sorted(labelled)) if labelled else tuple(exact)

def public_file_name(f):
    return f['file'].split('--',1)[-1]

def part_number(f):
    m=PART_RE.search(public_file_name(f))
    return {'1':1,'2':2,'one':1,'two':2}.get(m[1].lower()) if m else None

def safely_read(f, language):
    content=(SOURCE/f['file']).read_text(encoding='utf-8-sig')
    if len(content)>150000 or DANGEROUS.search(content):
        raise ValueError('source needs direct review before execution')
    if language=='Python':
        t=ast.parse(content)
        for n in ast.walk(t):
            if isinstance(n,(ast.Import,ast.ImportFrom)):
                modules=[a.name for a in n.names] if isinstance(n,ast.Import) else [n.module or '']
                if any(name.split('.')[0] not in SAFE_MODULES for name in modules):
                    raise ValueError('Python import outside the available standard-library runner')
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {
                'exec','eval','compile','__import__','breakpoint'}:
                raise ValueError('dynamic evaluation needs direct review')
    if language=='Rust' and not re.search(r'\bfn\s+main\s*\(',content) and not re.search(r'\bfn\s+(?:part1|part_1|solve|process)\s*\(',content):
        raise ValueError('Rust source has no standalone main')
    if language in {'C','C++'} and not re.search(r'\bmain\s*\(',content):
        raise ValueError('C or C++ source has no standalone main')
    return content

def candidate_groups(row,lang):
    files=[f for f in row['files'] if Path(f['file']).suffix[1:].lower() in SUPPORTED.get(lang,set())]
    if not files:
        return []
    # Links to Part 1 and Part 2 can be separate files in one submission.
    first=[f for f in files if part_number(f)==1]
    second=[f for f in files if part_number(f)==2]
    if lang == 'F#' and row['author'] == 'POGtastic':
        module = [f for f in files if f['file'].endswith('github-Library.fs')]
        solver = [f for f in files if f['file'].endswith('github-Program.fs')]
        if module and solver:
            return [('posted solver and Prelude module', module + solver)]
    if len(first)==len(second)==1:
        return [('paired source files',first+second)]
    if row['author']=='Ok-Builder-2348':
        pastes=[f for f in files if f['origin']=='paste']
        if len(pastes)==2:
            return [('paired pasted programs',pastes)]
    return [(public_file_name(f),[f]) for f in files]

def filenames(texts):
    base={'input','input.txt','in.txt','2026_01.txt','day1.txt','day01.txt','day_01.txt',
          'data.txt','in','in_d01','1.in','01.in','01.txt','1.txt','input1','input1.txt'}
    for s in texts:
        for name in re.findall(r'''["']([A-Za-z0-9._ -][A-Za-z0-9./_ -]{0,92})["']''',s):
            p=Path(name)
            if (not p.is_absolute() and '..' not in p.parts and
                    (re.search(r'(^|[/_. -])(?:in|data|input|inputs)[A-Za-z0-9_. -]*$',name,re.I)
                     or p.suffix in {'.in','.txt'} and not name.lower().startswith(('output','example','result')))):
                base.add(name)
    return base

def prep(w,days):
    paths=[]
    for name in sorted(days):
        p=w/name
        if p == w or not p.is_relative_to(w):
            continue
        try:
            p.parent.mkdir(parents=True,exist_ok=True)
            if p.is_dir():
                continue
            paths.append(p)
        except OSError:
            continue
    return [p for p in paths if not p.is_dir()]

def setup(paths,payload):
    for p in paths:
        p.write_bytes(payload)

def env_for(w):
    env = dict(PATH=os.environ['PATH'], TMPDIR=str(w),
               LC_ALL='C', PYTHONDONTWRITEBYTECODE='1',
               CLANG_MODULE_CACHE_PATH=str(WORK/'clang-cache'),
               JULIA_DEPOT_PATH=str(WORK/'julia-depot'),
               GOCACHE=str(WORK/'go-cache'), GOPATH=str(WORK/'go-workspace'),
               GOPROXY='off', GOTOOLCHAIN='local', GOENV='off', GOTELEMETRY='off',
               DOTNET_CLI_HOME=str(WORK/'dotnet-home'), DOTNET_CLI_TELEMETRY_OPTOUT='1',
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1', DOTNET_EnableDiagnostics='0')
    for name in ('DEVELOPER_DIR', 'SDKROOT'):
        if name in os.environ:
            env[name] = os.environ[name]
    return env

class LaunchTimeout(Exception):
    """The blocking launch exceeded its deadline."""


def launch_timeout(signum, frame):
    raise LaunchTimeout


def run(cmd,w,data=None,timeout=8,measure=False):
    # Keep every invocation bounded, including stray child processes.
    with open(w/'stdout.log','w+b') as out,open(w/'stderr.log','w+b') as err:
        start=perf_counter_ns()
        with Popen(cmd,cwd=w,stdin=-1 if data is not None else DEVNULL,stdout=out,stderr=err,
                   env=env_for(w),start_new_session=True) as p:
            try:
                if measure:
                    # Popen.wait(timeout=...) polls and rounds short launches
                    # up to its next sleep interval. Time the blocking wait.
                    signal.setitimer(signal.ITIMER_REAL, timeout)
                    p.communicate(data)
                else:
                    p.communicate(data,timeout=timeout)
            except (LaunchTimeout, TimeoutExpired):
                try:
                    os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                raise TimeoutExpired(cmd, timeout) from None
            finally:
                if measure:
                    signal.setitimer(signal.ITIMER_REAL, 0)
            elapsed=(perf_counter_ns()-start)/1e6
        out.seek(0);err.seek(0)
        return p.returncode,out.read(200000).decode(errors='replace'),err.read(200000).decode(errors='replace'),elapsed

def checked(cmd,w,timeout=35):
    code,_,err,_=run(cmd,w,timeout=timeout)
    if code:
        raise RuntimeError(err[-1400:].strip() or f'build exit {code}')

def put(w,name,body):
    f=w/name
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(body)
    return f

def has_haskell_package(code):
    return re.search(r'(?m)^\s*import.*(?:Data\.HashMap|Data\.Hashable|Data\.Vector|Streamly|ArgParser|Parser|Helpers\.Input)',code)

def has_rust_external_macros(code):
    return bool(re.search(r'(?m)^\s*(?:extern crate|include!|use (?!std|core|alloc|crate|self|super)\w+::)',code))

def ghc_flags():
    return [str(GHC),'-O2','-XGHC2021','-Wno-tabs','-v0']

def has_main(code):
    return re.search(r'(?m)^main\s*(?:=|::)',code)

HASKELL_WRAPPERS={
 'mstksg':('part1 s','part2 s','import Data.List (sortOn)\nimport Data.Ord (Down(..))\n'),
 'sheshanaag':('aoc01p1 (map read (lines s))','aoc01p2 (map read (lines s))',''),
 'kbielefe':('part1 (map read (lines s))','part2 (map read (lines s))',
              'import Data.List (sortOn,group,sort)\ntype Input = [Int]\n'),
}

def haskell_variants(row):
    author=row['author'];fs=row['files']
    if author=='Stano95':
        a=next(f for f in fs if f['file'].endswith('code-4.txt'))
        b=next(f for f in fs if f['file'].endswith('code-2.txt'))
        return [('full literate solution',[a,b])]
    if author=='vitelaSensei':
        base=[f for f in fs if 'day-01-base-only' in f['url']]
        order=[1,3,4,5,6,7,8,9,10,11,12]
        lookup={int(re.search(r'code-(\d+)',f['file'])[1]):f for f in base if re.search(r'code-(\d+)',f['file'])}
        input_type=next(f for f in fs if f['file'].endswith('code-2.txt'))
        return [('Prelude-only version',[lookup[1],input_type]+[lookup[x] for x in order[1:] if x in lookup])]
    return candidate_groups(row,'Haskell')

def haskell_compile(w,row,files):
    author=row['author']
    src=[(SOURCE/f['file']).read_text() for f in files]
    for text in src:
        if re.search(r'(?im)^\s*(?:\{-#.*(?:TemplateHaskell|OPTIONS_GHC)|foreign\s+import)',text) or DANGEROUS.search(text):
            raise ValueError('Haskell compiler extensions require review')
    if author=='Stano95':
        put(w,'Day1.hs',src[0])
        put(w,'Utils/Grouping.hs','module Utils.Grouping where\nimport Data.Map (Map,empty,insertWith)\n'+src[1])
        code='import Day1\nmain = do\n  part1 >>= print\n  part2 >>= print\n'
        note='Use the published grouping helper and call both entry points'
    elif author=='vitelaSensei':
        code='\n'.join(src)
        code=code.replace('module Day01BaseOnly where','module Main where')
        code+='\nmain = do\n  s <- getContents\n  print (part1 s)\n  print (part2 s)\n'
        note='Join code blocks from the Prelude-only article and add stdin main'
    elif author=='NeilNjae':
        code='import Data.List (sort, group)\n'+src[0]+'\ngetDataFileName :: IO FilePath\ngetDataFileName = pure "input.txt"\n'
        note='Add Data.List imports and supply the local input filename'
    elif author=='Quasido':
        code=src[0]
        code=code.replace('import Data.List (sortOn)','import Data.List (sortOn, foldl\\x27)'.replace('\\x27',chr(39)))
        code+='\nmain = getContents >>= mapM_ print . solution . map read . lines\n'
        note='Import foldl prime and add stdin main'
    elif author in HASKELL_WRAPPERS:
        x,y,extra=HASKELL_WRAPPERS[author]
        code=extra+src[0]+f'\nmain = do\n  s <- getContents\n  print ({x})\n  print ({y})\n'
        note='Add standard imports, input type if needed, and stdin main'
    elif has_main(src[0]) and not has_haskell_package(src[0]):
        code=src[0];note='Original main'
    else:
        raise ValueError('Haskell custom package, parser, or missing second part')
    put(w,'Main.hs',code)
    checked(ghc_flags()+['Main.hs','-o','solver'],w,timeout=50)
    return [['./solver']],note,filenames(src)|{'fixtures/input1.txt'}

def python_wrapper(source, author):
    t=ast.parse(source)
    args={n.name:n.args.args for n in t.body if isinstance(n,ast.FunctionDef)}
    def name(p):
        return next((x for x in (f'part{p}',f'part_{p}') if x in args),None)
    left,right=name(1),name(2)
    if author=='PhysPhD':
        wrapped='\n'.join('print('+line+')' if line.startswith('prod(') else line for line in source.splitlines())+'\n'
        return wrapped,'Print both posted product expressions'
    if author=='LightShadow':
        return source+'\nprint(a)\nprint(b)\n','Print the two answers already computed by the snippet'
    if author=='Conceptizual':
        return source.replace('.split("\\n")','.splitlines()'), 'Preserve line boundaries without a synthetic blank EOF row'
    if left and right and all(len(args[n])==1 for n in (left,right)) and not any(
            isinstance(n,(ast.Expr,ast.If,ast.With,ast.For,ast.While)) for n in t.body):
        # Only use straightforward source-declared argument types.
        anno=args[left][0].annotation
        if anno is not None:
            schema=ast.unparse(anno).replace(' ','')
            view={'str':'_study_text','list[str]':'_study_text.splitlines()',
                  'list[int]':'list(map(int, _study_text.split()))'}.get(schema)
            if view:
                boilerplate=''
                if author=='Teekomet':
                    boilerplate='def cleanString(s): return s.strip()\n'
                return source+f'\n{boilerplate}import sys as _study_sys\n_study_text=_study_sys.stdin.read()\nprint({left}({view}))\nprint({right}({view}))\n','Call both functions with their declared input type'
    return source,None

def fallback_boilerplate(w,row,lang,files):
    # Only map already-reviewed framework I/O cases. The posted solver
    # functions remain the work that runs inside each timed invocation.
    if len(files)!=1:
        return None
    author=row['author']; f=files[0]; source=(SOURCE/f['file']).read_text()
    if lang=='Perl' and author=='musifter':
        checked_source=safely_read(f,lang)
        put(w,'solver.pl','use feature "say"; use List::Util "product";\n'+checked_source)
        return [['/usr/bin/perl','solver.pl']],'Import the standard product function and enable say',set()
    if lang=='Python' and author=='Wayoshi' and 'from aocd.models import Puzzle' in source:
        io='import sys\nclass Puzzle:\n    def __init__(self, **kw): self.input_data=sys.stdin.read().rstrip("\\n")'
        put(w,'solve.py',source.replace('from aocd.models import Puzzle',io)+'\nprint(part1)\nprint(part2)\n')
        return [[sys.executable,'solve.py']],'Supply puzzle input offline and print the computed answers',set()
    if lang=='Python' and author=='morgoth1145':
        put(w,'lib/aoc.py','import sys\ndef get_input(*args): return sys.stdin.read()\ndef give_answer(*args): print(args[-1])\n')
        put(w,'solution.py',source)
        return [[sys.executable,'solution.py']],'Offline adapter for Advent input and answer calls',filenames([source])
    if lang=='Python' and author=='TiCoinCoin':
        put(w,'py_utils/parsers.py','from types import SimpleNamespace\nimport sys\ndef parse_args(): return SimpleNamespace(part=int(sys.argv[1]))\n')
        put(w,'solve.py',source)
        return [[sys.executable,'solve.py',str(i)] for i in (1,2)],'Offline argument adapter for both parts',{'inputs/solve.txt'}
    if lang=='Rust' and author=='maneatingape' and 'FastMap' in source:
        for helper in ('hash','parse','integer'):
            put(w,'util/'+helper+'.rs',(BASE/'helpers'/(helper+'.rs')).read_text())
        put(w,'solver.rs',source)
        put(w,'main.rs','mod util { pub mod hash; pub mod parse; pub mod integer; } mod solver; use std::io::Read;\nfn main(){let mut s=String::new();std::io::stdin().read_to_string(&mut s).unwrap();let p=solver::parse(&s);println!("{}\\n{}",solver::part1(&p),solver::part2(&p));}\n')
        checked(COMPILED[lang]+['main.rs','-o','solver'],w)
        return [['./solver']],'Upstream utility files and local stdin adapter',filenames([source])
    if lang=='Rust' and author=='terje_wiig_mathisen' and 'fn p1k' in source:
        code=re.sub(r'^use devtimer::.*\n','',source[:source.index('fn p1k')],flags=re.M)
        code+='\nfn main(){let s=fs::read_to_string("input.txt").unwrap();let (a,b)=process(&s);println!("{a}\\n{b}");}\n'
        put(w,'main.rs',code)
        checked(COMPILED[lang]+['main.rs','-o','solver'],w)
        return [['./solver']],'Use the posted fixed-width solver with a one-shot input runner',{'input.txt'}
    if lang=='Rust' and author=='WilkoTom' and 'get_daily_input(1,2026)' in source:
        code=source.replace('use aochelpers::get_daily_input;','').replace('get_daily_input(1,2026)?','std::fs::read_to_string("input.txt")?')
        put(w,'main.rs',code)
        checked(COMPILED[lang]+['main.rs','-o','solver'],w)
        return [['./solver']],'Replace online fetch with local input file',{'input.txt'}
    if lang=='Shell' and author=='SU_Locker':
        code=source.replace("cut -f8 -d' '","awk '{print $NF}'").replace("paste -sd '*'","paste -sd '*' -")
        put(w,'run.sh',code)
        return [['/bin/sh','run.sh']],'BSD-compatible count extraction and paste stdin',{'1.in'}
    if lang=='JavaScript' and author=='cicadanator' and 'export const run' in source:
        put(w,'solver.mjs',source)
        put(w,'run.mjs',"import fs from 'node:fs';import {run} from './solver.mjs';const {part1,part2}=run(fs.readFileSync(0,'utf8').trimEnd().split('\\n'));console.log(part1);console.log(part2);")
        return [['node','run.mjs']],'Call the exported runner with lines from stdin',set()
    if lang=='TypeScript' and author=='Old-Dinner4434':
        put(w,'solver.ts',source)
        put(w,'run.mjs',"import fs from 'node:fs';import {Day01Year2026} from './solver.ts';const d=new Day01Year2026();const s=fs.readFileSync(0,'utf8').trimEnd();console.log(d.first(s));console.log(d.second(s));")
        return [['node','run.mjs']],'Call both exported methods with stdin text',set()
    if lang=='JavaScript' and author=='PangolinNo7928':
        put(w,'run.cjs',"const input=require('node:fs').readFileSync(0,'utf8');\n"+source)
        return [['node','run.cjs']],'Bind the input variable to stdin',set()
    if lang=='TypeScript' and author=='pipdibble':
        put(w,'wrapper.mjs',"import fs from 'node:fs/promises';globalThis.Deno={args:['input.txt'],readTextFile:(path)=>fs.readFile(path,'utf8'),exit:(n)=>process.exit(n)};await import('./solver.ts');")
        put(w,'solver.ts',source)
        return [['node','wrapper.mjs']],'Supply Deno file and argument APIs through Node',{'input.txt'}
    if lang=='Lua' and author=='glebusharick':
        put(w,'solver.lua',source+'\nlocal d = read_input("input.txt")\nprint(part1(d))\nprint(part2(d))\n')
        return [['lua','solver.lua']],'Call the posted read and two solution functions',filenames([source])
    if lang=='Swift' and author=='Gryphon-63':
        # The original submission uses ~/Source Code/.../input.txt.
        # Prefer an I/O adapter only if that literal is still present.
        patched=re.sub(r'if let fileURL = URL\(string: "Source Code/Advent Of Code/[^\n]+\n\s*relativeTo: FileManager.default.homeDirectoryForCurrentUser\)',
                       'if let fileURL = Optional(URL(fileURLWithPath: file))',source)
        if patched!=source:
            put(w,'solver.swift',patched)
            checked(COMPILED[lang]+['solver.swift','-o','solver'],w)
            return [['./solver']],'Replace machine-local input path with equivalent local file',{'input.txt'}
    if lang=='Nim' and author=='p88h' and f['origin']=='pinned':
        return [[str(BASE/'helpers'/'nim-pinned')]],'Pinned published revision, stdin wrapper from the project comparison',set()
    if lang=='Nim' and author=='p88h' and 'input.ints' in source:
        helper=(BASE/'helpers'/'nim-common.nim').read_text()
        if 'iterator ints' not in helper:
            raise ValueError('Nim common.ints dependency requires upstream source')
        put(w,'common.nim',helper)
        put(w,'solver.nim',source)
        put(w,'main.nim','import solver\nlet d = parse(stdin.readAll())\necho part1(d)\necho part2(d)\n')
        checked([str(NIM),'c','-d:release','--hints:off','--nimcache:'+str(w/'nimcache'),'-o:runner','main.nim'],w,timeout=50)
        return [['./runner']],'Upstream common module and stdin entry point',set()
    return None


def dotnet_runner(w, row, lang, files):
    if not DOTNET or not DOTNET.is_file():
        raise FileNotFoundError('Set AOC_DAY1_DOTNET to an installed dotnet host')
    root = DOTNET.parent
    sdk = sorted((root / 'sdk').iterdir())[-1]
    profile = sorted((root / 'packs/Microsoft.NETCore.App.Ref').iterdir())[-1]
    refs = next((profile / 'ref').glob('net*'))
    tfm = refs.name
    framework = sorted((root / 'shared/Microsoft.NETCore.App').iterdir())[-1].name
    runtime = json.dumps({'runtimeOptions': {'tfm': tfm, 'framework': {
        'name': 'Microsoft.NETCore.App', 'version': framework}}})
    src = [safely_read(f, lang) for f in files]
    names = filenames(src)
    commands = []
    author = row['author']
    if lang == 'F#':
        tool = sdk / 'FSharp'
        code = '\n'.join(src)
        if author == 'POGtastic':
            paths = [put(w, name, text) for name, text in zip(('Prelude.fs', 'Program.fs'), src)]
            args = ['input.txt']
            note = 'Use the published Prelude and pass the local input path'
        elif author == 'r_so9':
            code = 'let input = System.IO.File.ReadLines("input.txt")\n' + code
            code += '\nprintfn "%d\\n%d" part1 part2\n'
            paths = [put(w, 'Program.fs', code)]
            args = []
            note = 'Bind the input lines and print the published values'
        elif author in {'lboshuizen', 'rumkuhgel'} and code.lstrip().startswith(('module', '///')):
            if author == 'lboshuizen':
                code = re.sub(r'(?m)^let Solve:.*\n?', '', code)
                body = ('let data = Day01.parse input\n'
                        'printfn "%d\\n%d" (Day01.part1 data) (Day01.part2 data)\n')
            else:
                code = code.split('let run () =')[0]
                body = 'printfn "%d\\n%d" (Day01.part1 input) (Day01.part2 input)\n'
            main = 'let input = System.IO.File.ReadAllLines("input.txt")\n' + body
            paths = [put(w, 'Day01.fs', code), put(w, 'Program.fs', main)]
            args = []
            note = 'Call both posted implementations with local input and print the answers'
        else:
            raise ValueError('F# source needs an entry point or its upstream helpers')
        checked([str(DOTNET), str(tool/'fsc.dll'), '--targetprofile:netcore', '--optimize+',
                 '--out:solver.dll', *map(str, paths)], w, timeout=45)
        shutil.copyfile(tool/'FSharp.Core.dll', w/'FSharp.Core.dll')
        put(w, 'solver.runtimeconfig.json', runtime)
        return [[str(DOTNET), 'solver.dll', *args]], note, names

    put(w, 'GlobalUsings.cs', 'global using System;\nglobal using System.IO;\n'
        'global using System.Linq;\nglobal using System.Collections.Generic;\n')
    wrappers = {
        'Xeekatar': (
            'namespace Puzzles.advent_2026; public abstract class Puzzle(string path) {'
            ' public string[] Lines => File.ReadAllLines(path);'
            ' public abstract long Part1(); public abstract long Part2(); }',
            'var d=new Puzzles.advent_2026.Day1("input.txt"); Console.WriteLine(d.Part1()); Console.WriteLine(d.Part2());'),
        'heijp06': ('', 'var d=new Src.Puzzle(System.Collections.Immutable.ImmutableList.CreateRange(File.ReadLines("input.txt")));'
            ' Console.WriteLine(d.Part1()); Console.WriteLine(d.Part2());'),
        'Lindi-CSO': ('namespace AdvenOfCode.Contracts; public interface IPuzzleSolver<T> {}',
            'var p=new AoC_2026.Day01(); Console.WriteLine(p.SolvePart1("input.txt")); Console.WriteLine(p.SolvePart2("input.txt"));'),
        'ktwrd': ('namespace AdventOfCode.Y2026; public interface IDayHandler {}'
            ' public sealed class AdventAttribute(int year, int day) : Attribute {}',
            'new AdventOfCode.Y2026.Day1().Run(File.ReadAllLines("input.txt"),out var a,out var b);'
            ' Console.WriteLine(a); Console.WriteLine(b);'),
        'Outrageous72': ('', 'Aoc2026.Day1();'),
        'ushahids': ('namespace AdventOfCode.Days.Day01; public interface ISolver {}',
            'var s=File.ReadAllText("input.txt").TrimEnd(); var p=new AdventOfCode.Days.Day01.Day01();'
            ' Console.WriteLine(p.PartOne(s)); Console.WriteLine(p.PartTwo(s));'),
    }
    for i, code in enumerate(src, 1):
        target = f'solver{i}'
        sources = ['GlobalUsings.cs', put(w, f'Program{i}.cs', code)]
        names |= {'input.txt'}
        if author in wrappers and (author!='Outrageous72' or 'static partial class' in code):
            shim, entry = wrappers[author]
            if shim:
                sources.append(put(w, f'Framework{i}.cs', shim))
            sources.append(put(w, f'Main{i}.cs', entry))
        checked([str(DOTNET), str(sdk/'Roslyn/bincore/csc.dll'), '-nologo', '-nostdlib',
                 '-optimize+', '-langversion:latest', '-out:'+target+'.dll',
                 *('-r:'+str(ref) for ref in sorted(refs.glob('*.dll'))),
                 *map(str,sources)], w, timeout=45)
        put(w, target+'.runtimeconfig.json', runtime)
        commands.append([str(DOTNET), target+'.dll'])
    return commands, 'Compile in Release mode with SDK imports and any needed entry point', names

def prepare(w,row,lang,files):
    special=fallback_boilerplate(w,row,lang,files)
    if special:
        return special
    if lang in {'C#', 'F#'}:
        return dotnet_runner(w, row, lang, files)
    if lang=='Haskell':
        if not GHC.exists():
            raise FileNotFoundError('GHC')
        return haskell_compile(w,row,files)
    src=[safely_read(f,lang) for f in files]
    commands=[]; notes=[]; paths=filenames(src)
    for index,source in enumerate(src,1):
        ext=Path(files[index-1]['file']).suffix
        if lang in RUNNERS:
            if lang=='Python':
                source,note=python_wrapper(source,row['author'])
                if note:
                    notes.append(note)
            if lang=='Perl':
                out=f'program{index}.pl'
                # -E enables say for one-liners but not scripts.
                put(w,out,'use feature "say";\n'+source)
                command=['/usr/bin/perl',out]
                notes.append('Enable Perl say')
            else:
                out=f'program{index}{ext}'
                put(w,out,source)
                if lang == 'awk' and ext == '.sh':
                    command = ['/bin/sh', out]
                elif lang == 'Bash' and source.startswith(('#!/bin/bash', '#!/usr/bin/env bash')):
                    command = ['/bin/bash', out]
                else:
                    command = RUNNERS[lang] + [out]
                if lang=='Julia' and 'ARGS[1]' in source:
                    command.append('input.txt')
                    notes.append('Pass local file as ARGS[1]')
            if lang in {'JavaScript','TypeScript'} and re.search(r'(?m)^(?:export )?(?:const|class|function) .*(?:first|part1)|^\s*export',source):
                if 'export' in source and not re.search(r'console\.log|process\.stdout',source):
                    raise ValueError('module exports need their own stdin adapter')
            commands.append(command)
        elif lang in COMPILED:
            out=f'program{index}{ext}'
            if lang=='Rust' and not re.search(r'\bfn\s+main\s*\(',source):
                if re.search(r'\binclude_(?:str|bytes)!',source):
                    raise ValueError('Rust solution embeds a compile-time input file')
                p1=re.search(r'(?m)^\s*(?:pub\s+)?fn\s+(part_?(?:1|one))\s*\(\w+:\s*&str\)\s*->\s*([^\n{]+)',source)
                p2=re.search(r'(?m)^\s*(?:pub\s+)?fn\s+(part_?(?:2|two))\s*\(\w+:\s*&str\)\s*->\s*([^\n{]+)',source)
                def result(p):
                    return p[1]+'(&s)'+('.unwrap()' if p[2].startswith(('Option<','Result<')) else '')
                if p1 and p2:
                    main=f'println!("{{}}\\n{{}}",{result(p1)},{result(p2)});'
                elif re.search(r'fn\s+solve\(\w+:\s*&str\)\s*->\s*\[\w+;\s*2\]',source):
                    main='let [a,b]=solve(&s); println!("{}\\n{}",a,b);'
                else:
                    raise ValueError('Rust solver functions need an explicit input-type adapter')
                source+='\nfn main(){use std::io::Read;let mut s=String::new();std::io::stdin().read_to_string(&mut s).unwrap();'+main+'}\n'
                notes.append('Add stdin and publication wrapper for both functions')
            if lang=='Rust' and has_rust_external_macros(source):
                raise ValueError('Rust crate imports need project-specific adapter')
            # An #include local file, embed, or hardcoded literal remains a compile or verification failure.
            put(w,out,source)
            target=f'solver{index}'
            compiler = COMPILED[lang]
            if lang == 'Go':
                checked(compiler + ['-o', target, out], w, timeout=75)
            else:
                checked(compiler + [out, '-o', target], w)
            commands.append(['./'+target])
        elif lang=='Nim':
            if not NIM.exists():
                raise FileNotFoundError('Nim')
            if 'AOCSolution' in source and row['author']=='Rush_Independent':
                source='import std/[tables, strutils, sequtils]\ntype AOCSolution[A,B] = tuple[part1:A,part2:B]\n'+source+'\nlet ans=solve(stdin.readAll().strip())\necho ans.part1\necho ans.part2\n'
                notes.append('Add stdlib imports, result type and stdin main')
            out=f'program{index}.nim';put(w,out,source)
            target=f'solver{index}'
            checked([str(NIM),'c','-d:release','--hints:off','--nimcache:'+str(w/'nimcache'),'-o:'+target,out],w,timeout=50)
            commands.append(['./'+target])
        elif lang=='SQL':
            if row['author'] != 'siddfinch' or not re.search(r'(?m)^\.import\s+input\.txt\s+\w+\s*$', source):
                raise ValueError('SQL entry needs its declared engine, schema and import adapter')
            # Route explanatory result sets away from stdout and keep both answer queries.
            source = re.sub(r'(?m)^\.headers\s+on\s*$', '.once /dev/null', source)
            source = source.replace('-- three least common IDs', '.once /dev/null\n-- three least common IDs')
            put(w, 'solver.sql', source)
            commands.append(['/usr/bin/sqlite3', '-bail', ':memory:', '.read solver.sql'])
            notes.append('SQLite with the posted local CSV import and answer queries')
    return commands,'; '.join(dict.fromkeys(notes)) or 'Original source, common fixture path or stdin',paths

def execute(commands,w,payload,with_arg=False,measure=False):
    values=[];ms=0
    for cmd in commands:
        args=cmd+(['input.txt'] if with_arg else [])
        code,out,err,dt=run(args,w,payload,measure=measure)
        ms+=dt
        if code:
            raise RuntimeError(err[-600:].strip() or out[-400:].strip() or f'run exit {code}')
        values.extend(output_values(out))
    return tuple(values),ms

def variants(data):
    for group in reviewed_submissions(data['comments'], load_reviews()):
        language = group['language']
        files = group['files']
        if language not in SUPPORTED or not files:
            continue
        row = dict(group['post'], files=files, replies=group['replies'])
        candidates = haskell_variants(row) if language == 'Haskell' else candidate_groups(row, language)
        for variant, selected in candidates:
            if all((SOURCE / f['file']).is_file() for f in selected):
                yield row, language, variant, selected


def verify_job(task,inputs,wants):
    index,row,language,variant,files=task
    r=dict(id=row['id'],author=row['author'],language=language,variant=variant,
           permalink=row['permalink'],files=[f['file'] for f in files],
           loc=sum(f['nonblank_loc'] for f in files),bytes=sum(f['bytes'] for f in files),
           followup_comments=row['replies'])
    w=WORK/f'program-{index:03}'
    w.mkdir(exist_ok=True)
    try:
        cmds,note,names=prepare(w,row,language,files)
        paths=prep(w,names)
        r.update(adapter=note,invocations=len(cmds),validation={})
        use_arg=False
        observed={}
        fixture_used={}
        allowed=set(inputs)
        for name,payload in inputs.items():
            expected=wants[name]
            if row['author']=='terje_wiig_mathisen' and 'fixed-width solver' in note:
                if name=='example':
                    # The posted fixed-width parser expects exactly four bytes
                    # per ID. Keep the example counts and shift IDs to its domain.
                    payload=b''.join(str(int(n)+100).encode()+b'\n' for n in payload.splitlines())
                    expected=answer(payload)
                    fixture_used[name]='three-digit version of example'
                    allowed.discard(name)
                assert all(len(line)==3 and line.isdigit() for line in payload.splitlines())
            setup(paths,payload)
            try:
                if name == 'example':
                    requires_path = any(re.search(r'\b(?:argv|std::env::args|os\.Args|ARGS)\b',
                                                  (SOURCE / f['file']).read_text()) for f in files)
                    try:
                        seen, _ = execute(cmds, w, payload)
                    except RuntimeError:
                        if not requires_path:
                            raise
                        seen, _ = execute(cmds, w, payload, True)
                        use_arg = True
                    if not use_arg and not seen and requires_path:
                        seen, _ = execute(cmds, w, payload, True)
                        use_arg = True
                else:
                    seen, _ = execute(cmds, w, payload, use_arg)
                observed[name]=seen
                r['validation'][name]='pass' if seen==expected else f'expected {expected}, got {seen}'
                if len(seen)==1 and seen[0] in wants[name]:
                    r['one_part']=True
            except (OSError,RuntimeError,TimeoutExpired) as error:
                r['validation'][name]=str(error)[-680:]
        reverse=row['author']=='4HbQ' and all(observed.get(k)==v[::-1] for k,v in wants.items())
        if reverse:
            r['adapter']+='; read the documented least-first output order'
            r['validation']={k:'pass' for k in inputs}
        if set(r['validation'].values())=={'pass'}:
            r.update(status='verified',samples_ms={k:[] for k in inputs if k in allowed},with_input_arg=use_arg,
                     validation_fixture_overrides=fixture_used)
            return r,[(cmds,w,paths,use_arg,reverse)]
        r.update(status='one_answer' if r.get('one_part') else 'validation_failed')
        if all(observed.get(k) in ((v[0],),(v[1],)) for k,v in wants.items()):
            part=next(i for i in (0,1) if all(observed.get(k)==(v[i],) for k,v in wants.items()))
            r['verified_part']=part+1
            return r,[(cmds,w,paths,use_arg,False)]
    except (OSError,RuntimeError,ValueError,TimeoutExpired,SyntaxError) as error:
        r.update(status='adapter_or_build_needed',reason=str(error)[-900:])
    return r,None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=15)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--languages',nargs='+')
    p.add_argument('--validation-only',action='store_true')
    p.add_argument('--suffix',default='')
    opts=p.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(25*1024*1024,25*1024*1024))
    inputs={k:(WORK/(k+'.txt')).read_bytes() for k in ('example','puzzle')}
    wants={k:answer(v) for k,v in inputs.items()}
    inv=json.loads((BASE/'archive-inventory.json').read_text())
    inventory=list(variants(inv))
    tasks=[(i,*e) for i,e in enumerate(inventory) if not opts.languages or e[1] in opts.languages]
    rows=[];jobs=[];parts=defaultdict(dict)
    out=WORK/('expanded-timings'+opts.suffix+'.json')
    print('Checking',len(tasks),'candidate variants',flush=True)
    with ThreadPoolExecutor(max_workers=opts.workers) as workers:
        for row,job in workers.map(lambda t:verify_job(t,inputs,wants),tasks):
            rows.append(row)
            if job and row['status']=='verified':
                jobs.append((row,job))
            elif job and row.get('verified_part'):
                parts[row['id'],row['language']].setdefault(row['verified_part'],(row,job))
            print(row['status'],row['author'],row['language'],row['variant'],flush=True)
    for key,group in parts.items():
        if len(group)!=2 or any((r['id'],r['language'])==key for r,_ in jobs):
            continue
        x,jobx=group[1];y,joby=group[2]
        r=dict(x,variant='paired published parts',status='verified',files=x['files']+y['files'],
               adapter='Run the two independently verified parts in order',invocations=x['invocations']+y['invocations'],
               loc=x['loc']+y['loc'],bytes=x['bytes']+y['bytes'],
               validation={k:'pass' for k in inputs},samples_ms={k:[] for k in inputs})
        for field in ('one_part','verified_part'):
            r.pop(field,None)
        rows.append(r)
        jobs.append((r,jobx+joby))
    if not opts.languages:
        control=BASE/'helpers'/'mech-both'
        if control.exists():
            w=WORK/'mech-control'
            w.mkdir(exist_ok=True)
            cmd=[[str(control)]]
            for k,v in inputs.items():
                seen,_=execute(cmd,w,v)
                if seen!=wants[k]:
                    raise ValueError(('Mech control',k,wants[k],seen))
            source=(BASE/'helpers'/'mech-both.mec').read_bytes()
            r=dict(id='local-mech',author='Mech',language='Mech',variant='both.mec thin AOT',
                   permalink=None,files=['mech-both.mec'],adapter='Cranelift standalone thin host',
                   invocations=1,loc=sum(bool(l.strip()) for l in source.splitlines()),bytes=len(source),
                   status='verified',validation={k:'pass' for k in inputs},samples_ms={k:[] for k in inputs})
            rows.append(r)
            jobs.append((r,[(cmd,w,[],False,False)]))
    print('Verified',len(jobs),'of',len(rows),flush=True)
    def save():
        data=dict(rounds=opts.rounds if not opts.validation_only else 0,
                 host=os.uname().sysname+' '+os.uname().release+' '+os.uname().machine,
                 window='launch to exit with blocking child wait', inputs={k:dict(bytes=len(v),sha256=sha256(v).hexdigest(),
                 count=len(v.splitlines()),answers=wants[k]) for k,v in inputs.items()},
                 variants=rows)
        out.write_text(json.dumps(data,indent=2)+'\n')
    save()
    if opts.validation_only:
        return
    signal.signal(signal.SIGALRM, launch_timeout)
    rng=Random(202612011)
    ongoing=jobs[:]
    for name,payload in inputs.items():
        for _,group in ongoing:
            for _,_,paths,_,_ in group:
                setup(paths,payload)
        for index in range(-2,opts.rounds):
            for r,job in rng.sample(ongoing,len(ongoing)):
                if name not in r['samples_ms']:
                    continue
                try:
                    seen=();t=0
                    for cmds,w,paths,with_arg,reverse in job:
                        part,elapsed=execute(cmds,w,payload,with_arg,measure=True)
                        seen+=part[::-1] if reverse else part
                        t+=elapsed
                    if seen!=wants[name]:
                        raise ValueError(f'expected {wants[name]}, got {seen}')
                    if index>=0:
                        r['samples_ms'][name].append(round(t,6))
                except (ValueError,RuntimeError,TimeoutExpired,OSError) as e:
                    r.update(status='failed_during_timing',reason=str(e)[-500:])
                    ongoing.remove((r,job))
            if index in {0,4,9,opts.rounds-1}:
                print(name,'round',index+1,'active',len(ongoing),flush=True)
        save()
    for r,_ in ongoing:
        r['median_ms']={k:median(v) for k,v in r['samples_ms'].items()}
    save()
if __name__=='__main__':
    main()
