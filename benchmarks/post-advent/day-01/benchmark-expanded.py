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
import argparse, ast, json, os, re, resource, shutil, signal, sys, tempfile

BASE=Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
from submission_reviews import load_reviews, reviewed_submissions
from recovery_adapters import recovered_program
WORK=BASE/'execution'
SOURCE=BASE/'sources'
SUPPORTED={
 'Python':{'py'}, 'JavaScript':{'js','mjs','cjs'}, 'TypeScript':{'ts','mts','cts'},
 'Rust':{'rs'}, 'C':{'c'}, 'C++':{'cpp','cxx','cc','hpp','ixx'}, 'Bash':{'sh'}, 'Shell':{'sh'},
 'Lua':{'lua'}, 'Perl':{'pl','sh'}, 'Ruby':{'rb'}, 'Julia':{'jl'}, 'Swift':{'swift'},
 'Fortran':{'f','f90','f95'}, 'SQL':{'sql'}, 'Nim':{'nim'}, 'Haskell':{'hs'},
 'awk':{'awk','sh'}, 'dc':{'dc','sh'}, 'Go':{'go'}, 'C#':{'cs'}, 'F#':{'fs','fsx'},
 'PowerShell':{'ps1'}, 'OCaml':{'ml'}, 'Java':{'java'}, 'Kotlin':{'kt'}, 'Clojure':{'clj'},
 'Zig':{'zig'}, 'Odin':{'odin'}, 'Uiua':{'ua'}, 'Common Lisp':{'lisp'}, 'Lisp':{'lisp'},
 'Scheme':{'scm','sls'}, 'Forth':{'fs'}, 'R':{'r'}, 'Raku':{'raku','rakumod','p6'},
 'Racket':{'rkt'}, 'Prolog':{'pl','pro'}, 'Vim':{'vim'},'PHP':{'php'},
 'Elixir':{'exs','ex'}, 'Scala':{'scala'}, 'D':{'d'}, 'Pascal':{'pas'},
 'Crystal':{'cr'}, 'Emacs Lisp':{'el'}, 'Goal':{'goal','txt'}, 'Ivy':{'ivy','txt'},
 'Rockstar':{'rock','txt'}, 'BQN':{'bqn','txt'}, 'Easylang':{'el'}, 'APL':{'apl'}, 'COBOL':{'cob'},
 'Gleam':{'gleam'}, 'Ada':{'ada'}, 'Roc':{'roc'},
 'Factor':{'factor'}, 'Fuzion':{'fz'}, 'J':{'ijs'}, 'Lean 4':{'lean'},
 'Nilang':{'nl'}, 'Tinsel':{'tin','txt'}, 'Quest':{'quest','txt'},
 'Intcode':{'intcodes'},
}
RUNNERS={
  'Python':[sys.executable], 'JavaScript':['node'], 'TypeScript':['node'],
  'Bash':['/bin/sh'], 'Shell':['/bin/sh'],'Lua':['lua'],'Perl':['/usr/bin/perl','-E'],
  'awk':['/usr/bin/awk','-f'], 'dc':['/bin/sh'],
  'Ruby':['ruby'],'Julia':['julia','--startup-file=no','--history-file=no'],
}
COMPILED={
 'Rust':['rustc','--edition=2024','-O','-C','target-cpu=native'],
 'C':['clang','-O3','-std=gnu17','-mcpu=apple-m1'],
 'C++':['clang++','-O3','-std=c++2b','-mcpu=apple-m1'],
 'Swift':['swiftc','-O'],'Fortran':['gfortran','-O3'],
 'Go':['go','build','-buildvcs=false'],
 'OCaml':['ocamlopt','-O3'],
}
SAFE_MODULES=set('collections math sys os re pathlib time functools itertools operator typing dataclasses array heapq argparse fileinput string io statistics pprint bisect json enum copy inspect numbers fractions decimal textwrap'.split())
PART_RE=re.compile(r'(?:part[-_ ]*|(?:^|[-_.])(?:pt|p|q))(1|2|one|two)(?:$|[-_.])',re.I)
DANGEROUS=re.compile(r'(?i)\b(?:curl|wget|password|session[_ ]?cookie|sudo|chmod|ssh|keychain|nsworkspace|dlopen|loadlibrary|ptrace|socket|requests|subprocess|os\.system|rm\s+-rf)\b')
GHC=Path(os.environ.get('AOC_DAY1_GHC',str(BASE/'toolchains'/'ghc'/'bin'/'ghc')))
DOTNET=Path(os.environ['AOC_DAY1_DOTNET']).resolve() if 'AOC_DAY1_DOTNET' in os.environ else None
RUST_LIBS=os.environ.get('AOC_DAY1_RUST_LIBS')
NIM=Path(os.environ.get('AOC_DAY1_NIM') or shutil.which('nim') or BASE/'toolchains'/'nim'/'bin'/'nim')

def answer(data):
    c=Counter(map(int,data.split()))
    pairs=c.most_common()
    assert len(pairs)>=6 and pairs[2][1]>pairs[3][1] and pairs[-4][1]>pairs[-3][1]
    return tuple(str(prod(n for n,_ in p)) for p in (pairs[:3],pairs[-3:]))

def output_values(s):
    # Parse bare answer lines, two-number tuples and explicitly labelled parts.
    exact=[]; labelled={}; products=[]
    s=re.sub(r'\x1b\[[0-9;]*m','',s)
    for line in s.splitlines():
        line=line.strip()
        line = re.sub(r'^\[1\]\s+','',line)
        listed = re.fullmatch(r'Part\s+([12]):\s+\d+(?:\s+\d+)*\s*->\s*(\d+)',line,re.I)
        if listed:
            labelled[int(listed[1])] = listed[2]
            continue
        product = re.fullmatch(r'(?:Product|Final answer|Answer)\s*[:=]\s*(\d+)',line,re.I)
        if product:
            products.append(product[1])
            continue
        line = re.sub(r'^(Result\s+[12]):',lambda m: 'Part '+m[1][-1]+':',line,flags=re.I)
        mapping = re.fullmatch(r'\{:part-1 (\d+),? :part-2 (\d+)\}', line)
        if mapping:
            exact.extend(mapping.groups())
            continue
        pair = re.findall(r'Part ([12]):\s*(\d+)', line, re.I)
        if len(pair) == 2:
            labelled.update((int(part), number) for part, number in pair)
            continue
        rendered_product = re.fullmatch(r'The result is \(.*\)\s+(\d+)',line)
        if rendered_product:
            products.append(rendered_product[1])
            continue
        line = re.sub(r'(?i)\bpart (one|two)\b',lambda m: 'part '+('1' if m[1].lower()=='one' else '2'),line)
        line = re.sub(r'(?i)^(Part[ _]?[12])\s+(?:result|answer)\s*:',r'\1:',line)
        line = re.sub(r'(?i)^(Part[ _]?[12])\s+\([^)]*\):',r'\1:',line)
        line = re.sub(r'(?i)^(Part[ _]?[12]:\s*\d+)\s+\([^)]*\)$',r'\1',line)
        line = re.sub(r'(?i)^([36]? ?(?:most|least)) frequent(?: multiplied)?\s*:?\s+(\d+)$',r'\1 common: \2',line)
        m=re.fullmatch(r'(?:(?:solution for |(?:final )?answer (?:to (?:the )?)?)?part[ _-]*|p|ans(?:wer)?[ _-]*)([12])\s*(?:answer\s*)?(?:[:=]|is)\s*(?:the answer is\s*)?(\d+)',line,re.I)
        if m:
            labelled[int(m[1])]=m[2]
            continue
        word=re.fullmatch(r'(one|two|(?:the three |3 )?(?:most|least) common(?: values)?)\s*:\s*(\d+)',line,re.I)
        if word:
            labelled[1 if word[1].lower() == 'one' or 'most' in word[1].lower() else 2]=word[2]
            continue
        m=re.fullmatch(r'\[part_([12])\]\s*Result:\s*(\d+)',line,re.I)
        if m:
            labelled[int(m[1])]=m[2]
            continue
        m=re.fullmatch(r'[\[({]?\s*(\d+)(?:\.0+)?\s*(?:(?:[,| \t]+)\s*(\d+)(?:\.0+)?)?\s*[\])}]?',line)
        if m:
            exact.extend(x for x in m.groups() if x)
    values = [labelled[k] for k in sorted(labelled)] if labelled else (products or exact)
    return tuple(value.lstrip('0') or '0' for value in values)

def public_file_name(f):
    return f['file'].split('--',1)[-1]

def part_number(f):
    m=PART_RE.search(public_file_name(f))
    return {'1':1,'2':2,'one':1,'two':2}.get(m[1].lower()) if m else None

def safely_read(f, language):
    content=(SOURCE/f['file']).read_text(encoding='utf-8-sig')
    if language in {'C','C++','Rust'}:
        content = content.replace(r'\_', '_').replace('\u00a0',' ')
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
    if lang == 'Lean 4' and row['author'] == 'Sad_Listen_4414':
        files = [f for f in files if public_file_name(f) == 'github-Solution.lean']
    fallback_files = {
        ('C#', 'encse'): {'source_page-code-1.txt'},
        ('JavaScript', 'IvanR3D'): {'source_page-code-1.txt'},
        ('Nim', 'pietroppeter'): {'source_page-code-1.txt'},
        ('Bash', 'greycat70'): {'source_page-1a', 'source_page-1b'},
        ('C', 'Fenomorf'): {'pastebin-paste.txt', 'pastebin-paste-5e039056.txt'},
    }
    if not files:
        filenames = fallback_files.get((lang, row['author']), set())
        files = [f for f in row['files'] if public_file_name(f) in filenames]
    if not files:
        return []
    # Links to Part 1 and Part 2 can be separate files in one submission.
    first=[f for f in files if part_number(f)==1]
    second=[f for f in files if part_number(f)==2]
    if lang == 'Rust' and row['author'] == 'lunar_mycroft':
        by_suffix = {public_file_name(f): f for f in files}
        revisions = (
            ('paired source files', 'github-part1.rs', 'github-part2.rs'),
            ('paired revised source files', 'github-part1-3fef7f62.rs', 'github-part2-e7245efd.rs'),
        )
        return [(label, [by_suffix[a], by_suffix[b]]) for label, a, b in revisions
                if a in by_suffix and b in by_suffix]
    if lang == 'BQN' and row['author'] == 'flwyd':
        linked = [f for f in files if f['file'].endswith('github-day1.bqn')]
        if linked:
            return [(public_file_name(linked[0]), linked)]
    if lang == 'Bash' and row['author'] == 'greycat70' and len(files) == 2:
        return [('paired published parts', files)]
    if lang == 'F#' and row['author'] == 'POGtastic':
        module = [f for f in files if f['file'].endswith('github-Library.fs')]
        solver = [f for f in files if f['file'].endswith('github-Program.fs')]
        if module and solver:
            return [('posted solver and Prelude module', module + solver)]
    if lang == 'F#' and row['author'] == 'giacomo_hb':
        by_suffix = {public_file_name(f): f for f in files}
        names = ('github-Common.fs','github-Part1.fs','github-Part2.fs')
        if all(n in by_suffix for n in names):
            return [('posted shared solver and both parts', [by_suffix[n] for n in names])]
    if lang in {'Pascal','COBOL'} and row['author'] in {'NullQuantity325573','GaloisGirl2'} and len(files)==2:
        return [('paired published programs',files)]
    if lang == 'Bash' and row['author'] == 'Smylers' and len(files)==2:
        return [('posted command with its history substitution',files)]
    if lang == 'Rockstar' and len(files)==2:
        return [('paired published Rockstar parts',files)]
    if lang == 'Go' and row['author'] == 'sirgwain':
        return [(public_file_name(f),[f]) for f in row['files'] if Path(f['file']).suffix in {'.go','.s'}]
    if row['author'] in {'osalbahr', 'lurkerburzerker'} and len(files) == 2:
        return [('paired published parts', files)]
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
    env = dict(PATH=os.environ['PATH'], TMPDIR=str(w/'tmp'),
               LC_ALL='C', PYTHONDONTWRITEBYTECODE='1',
               CLANG_MODULE_CACHE_PATH=str(WORK/'clang-cache'),
               JULIA_DEPOT_PATH=str(WORK/'julia-depot'),
               GOCACHE=str(WORK/'go-cache'), GOPATH=str(WORK/'go-workspace'),
               GOPROXY='off', GOTOOLCHAIN='local', GOENV='off', GOTELEMETRY='off',
               DOTNET_CLI_HOME=str(WORK/'dotnet-home'), DOTNET_CLI_TELEMETRY_OPTOUT='1',
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1', DOTNET_EnableDiagnostics='0',
               POWERSHELL_TELEMETRY_OPTOUT='1',
               PSModuleAnalysisCachePath=str(WORK/'powershell-module-cache'),
               XDG_CACHE_HOME=str(w/'cache'), XDG_CONFIG_HOME=str(w/'config'),
               XDG_DATA_HOME=str(w/'data'))
    for name in ('DEVELOPER_DIR', 'SDKROOT', 'JAVA_HOME', 'SBCL_HOME', 'OCAMLLIB', 'R_HOME',
                 'LD_LIBRARY_PATH', 'DYLD_FALLBACK_LIBRARY_PATH', 'KOTLIN_HOME',
                 'CHICKEN_REPOSITORY_PATH', 'ERL_ROOTDIR', 'ERL_FLAGS', 'NQP_HOME', 'RAKUDO_HOME'):
        if name in os.environ:
            env[name] = os.environ[name]
    return env

class LaunchTimeout(Exception):
    """The blocking launch exceeded its deadline."""


def launch_timeout(signum, frame):
    raise LaunchTimeout


def wait_peak_rss(process, data):
    """Feed the usual stdin pipe and collect the invocation's high-water RSS."""
    if data is not None:
        with process.stdin:
            try:
                pending = memoryview(data)
                while pending:
                    pending = pending[os.write(process.stdin.fileno(), pending):]
            except BrokenPipeError:
                pass  # File-reading programs may exit without consuming stdin.
    _, status, usage = os.wait4(process.pid, 0)
    process.returncode = os.waitstatus_to_exitcode(status)
    # Darwin reports bytes. Linux reports KiB.
    return usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)


def run(cmd,w,data=None,timeout=8,measure=False,peak_memory=False,discard_stdout=False):
    # Keep every invocation bounded, including stray child processes.
    with open(w/'stdout.log','w+b') as out,open(w/'stderr.log','w+b') as err:
        start=perf_counter_ns()
        with Popen(cmd,cwd=w,stdin=-1 if data is not None else DEVNULL,
                   stdout=DEVNULL if discard_stdout else out,stderr=err,
                   env=env_for(w),start_new_session=True,bufsize=0 if peak_memory else -1) as p:
            try:
                if peak_memory:
                    signal.setitimer(signal.ITIMER_REAL, timeout)
                    rss_bytes = wait_peak_rss(p, data)
                    if rss_bytes <= 0:
                        raise ValueError('Operating system did not report a positive peak RSS')
                elif measure:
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
                if measure or peak_memory:
                    signal.setitimer(signal.ITIMER_REAL, 0)
            elapsed=(perf_counter_ns()-start)/1e6
        out.seek(0);err.seek(0)
        metric = rss_bytes if peak_memory else elapsed
        return p.returncode,out.read(200000).decode(errors='replace'),err.read(200000).decode(errors='replace'),metric

def checked(cmd,w,timeout=35):
    code,out,err,_=run(cmd,w,timeout=timeout)
    if code:
        raise RuntimeError((err or out)[-1800:].strip() or f'build exit {code}')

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

def python_framework(w, row, files):
    author = row['author']
    read = lambda name: (SOURCE / name['file']).read_text(encoding='utf-8-sig')
    snippets = [read(f) for f in files]
    names = filenames(snippets)
    adapter = 'Supply the local fixture and call the published entries'
    if author == 'osalbahr' and len(snippets) == 2:
        code = '\n'.join(snippets)
        note = 'Run both posted blocks in their shared Python session'
    elif len(snippets) != 1:
        return None
    else:
        source, = snippets
        note = adapter
        if author in {'JWinslow23','xavdid'}:
            source = re.sub(r'(?m)^from .*base import .+\n|^[ \t]*@answer\(.+\)\n','',source)
            glue = ('class IntSplitSolution:\n'
                    '    def __init__(self, text): self.input = list(map(int, text.split()))\n')
            code = ('from collections import Counter\nfrom math import prod\nimport sys\n'
                    + glue + source + '\nprint(*Solution(sys.stdin.read()).solve(),sep="\\n")\n')
        elif author in {'AKSrandom','AverageInfamousEnjoy'}:
            source = re.sub(r'(?m)^import aoc_(?:lube|helper)\n|^aoc_(?:helper|lube)\.(?:lazy_test|lazy_submit|submit)\(.*\n','',source)
            source = re.sub(r'aoc_(?:helper|lube)\.fetch\([^)]*\)', '_study_sys.stdin.read()', source)
            code = 'import sys as _study_sys\n'+source+'\nprint(part_one())\nprint(part_two())\n'
        elif author == 'hrunt':
            code = source.replace('import aoc','').replace("aoc.inputfile('input.txt')", "'input.txt'")
        elif author == 'HaskellLisp_green':
            code = 'from collections import Counter\nfrom functools import reduce\nfrom operator import mul\n'+source
        elif author == 'ebdbbb':
            code = source.replace('"part 2:" reduce', '"part 2:", reduce')
            note = 'Restore the missing print separator in the archived snippet'
        elif author == 'jacoman10':
            code = '\n'.join(line for line in source.splitlines() if not line.startswith('<Additional'))
            code += '\nimport sys\nprint(*day_1_fast(sys.stdin.read().split()),sep="\\n")\n'
        elif author == 'Sudowiec':
            code = re.sub(r'(?m)^TASK_PATH.*$', 'TASK_PATH = Path(".")', source)
            code = code.split('if __name__')[0] + '\nfor PART in (1, 2):\n    main()\n'
            note = 'Use the posted part switch for each answer and supply the local input'
        elif author == 'AllanTaylor314':
            code = source.replace('os.chdir(os.path.dirname(__file__))','').replace('../inputs/2026/01.txt','input.txt')
        else:
            return None
    if DANGEROUS.search(code):
        raise ValueError('Transformed source needs direct review')
    ast.parse(code)
    file = put(w,'solve.py',code)
    return [[sys.executable,file.name]],note,names | {'input.txt'}

def rust_framework(w, row, files):
    if len(files) != 1:
        return None
    file, = files
    source = (SOURCE / file['file']).read_text(encoding='utf-8-sig').replace('\u00a0',' ')
    author = row['author']
    read = ('use std::io::Read; let mut input=String::new();'
            'std::io::stdin().read_to_string(&mut input).unwrap();')
    # An independent entry-point wrapper only supplies fixtures and publishes answers.
    preamble = ''
    body = None
    libs = []
    note = 'Call the posted Rust functions with local input'
    if author == 'themanushiya':
        source = source.replace('concat!(env!("CARGO_MANIFEST_DIR"), "/data.txt")','"data.txt"')
    elif author in {'Ok-Bus4754','pkusensei','ThunderChaser','RookBe'}:
        if author == 'Ok-Bus4754' and file['file'].endswith('github-lib.rs'):
            body = 'println!("{}\\n{}",part_1(&input).unwrap(),part_2(&input).unwrap());'
            libs = ['itertools','anyhow']
        elif author == 'pkusensei':
            preamble = 'use itertools::Itertools;\n'
            body = 'let [a,b]=solve(&input);println!("{a}\\n{b}");'
            libs = ['itertools']
        elif author == 'ThunderChaser' and 'pub fn part_one' in source:
            preamble = 'use itertools::Itertools;\n'
            body = 'println!("{}\\n{}",part_one(&input).unwrap(),part_two(&input).unwrap());'
            libs = ['itertools']
        elif author == 'RookBe':
            source = source.replace('use crate::{AoCData, AoCResult};','')
            preamble = ('type AoCResult<T> = Result<T, Box<dyn std::error::Error>>; '
                        'trait AoCData<\'a>:Sized { fn try_new(input:&\'a str)->AoCResult<Self>;'
                        'fn part_1(&self)->AoCResult<impl std::fmt::Display>;'
                        'fn part_2(&self)->AoCResult<impl std::fmt::Display>; }\n')
            body = 'let d=Data::try_new(&input).unwrap();println!("{}\\n{}",d.part_1().unwrap(),d.part_2().unwrap());'
            libs = ['itertools']
        else:
            return None
    elif author in {'vubik','Pitiful-Oven-3570'} and 'pub fn part2(input:' in source:
        source = re.sub(r'(?m)^.*\binclude_str!.*\n','',source)
        body = 'println!("{}\\n{}",part1(&input),part2(&input));'
    elif author == 'Aoyaba-Poett' and 'include_str!' in source:
        source = re.sub(r'include_str!\("[^"]+"\)', 'std::fs::read_to_string("input.txt").unwrap()', source)
        note = 'Read the fixture at launch in place of embedding the prior input file'
    elif author == 'KyxeMusic' and 'fn solve(ids:' in source:
        preamble = 'use std::collections::HashMap;\n'
        body = 'let v:Vec<usize>=input.split_whitespace().map(|n|n.parse().unwrap()).collect(); solve(&v);'
    elif author == 'aknusmag':
        source = re.sub(r'(?m)^use AdventOfCode2026::solve;\n','',source)
        source = re.sub(r'(?s)fn main\(\) \{.*?\n\}','',source,count=1)
        body = 'println!("{}\\n{}",part1(parse(&input)),part2(parse(&input)));'
    elif author == 'terje_wiig_mathisen' and 'pub fn process' in source and 'fn p1k' not in source:
        body = 'let (a,b)=process(&input);println!("{a}\\n{b}");'
        note = 'Call the published fixed-width solver from stdin'
    else:
        return None
    if DANGEROUS.search(source):
        raise ValueError('Source needs direct review before adding a Rust entry point')
    if libs and not RUST_LIBS:
        raise FileNotFoundError('Set AOC_DAY1_RUST_LIBS to the offline Rust dependency rlibs')
    link = ['-L','dependency='+RUST_LIBS] + [arg for name in libs
            for arg in ('--extern', f'{name}={RUST_LIBS}/lib{name}.rlib')] if libs else []
    if body:
        source = preamble+source+'\nfn main(){'+read+body+'}\n'
    put(w,'main.rs',source)
    checked(COMPILED['Rust']+link+['main.rs','-o','solver'],w)
    return [['./solver']],note,filenames([source])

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
    if lang == 'Python' and author == 'cgrandsjo':
        # This exact posted expression evaluates the product of input strings.
        # Both fixtures are known decimal integers and execution is sandboxed.
        ast.parse(source)
        put(w,'solver.py',source)
        return [[sys.executable,'solver.py',part,'input.txt'] for part in ('a','b')], \
            'Use the posted part switches with the decimal fixture',{'input.txt'}
    if lang == 'Go' and author == 'sirgwain':
        source = safely_read(f,lang)
        wrapper = ('package main\nimport ("os"; "io"; "fmt")\n'
                   'func main(){ data,err:=io.ReadAll(os.Stdin); if err!=nil {panic(err)};'
                   ' a,b:=solve(data);fmt.Println(a);fmt.Println(b) }\n')
        if f['file'].endswith('.s'):
            put(w,'solve_arm64.s',source)
            wrapper += '\nfunc solve(input []byte) (s1r int, s2r int)\n'
        else:
            code = '\n'.join(line for line in source.splitlines() if not line.startswith('//go:build'))
            put(w,'solve.go',code.replace('package day1','package main',1))
        put(w,'main.go',wrapper)
        put(w,'go.mod','module study/solver\ngo 1.26\n')
        checked(['go','build','-buildvcs=false','-o','solver','.'],w,timeout=45)
        return [['./solver']],'Call the posted fixed-width solver from Go with identical stdin bytes',set()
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
            patched = patched.replace('rawInput.components(separatedBy: .newlines)',
                                      'rawInput.split(whereSeparator: \\.isNewline).map(String.init)')
            put(w,'solver.swift',patched)
            checked(COMPILED[lang]+['solver.swift','-o','solver'],w)
            return [['./solver']],'Replace machine-local input path with equivalent local file',{'input.txt'}
    if lang == 'Swift' and author == 'SpaceHonk':
        source = safely_read(f,lang).replace('import AoCTools','import Foundation')
        source = source.replace(': AdventOfCodeDay','')
        source = source.replace('.lines', '.split(whereSeparator: \\.isNewline)')
        main = ('@main struct Main { static func main() async throws {'
                ' let s=try String(contentsOfFile: "input.txt",encoding:.utf8);'
                ' let d=Day01(input:s);print(await d.part1());print(await d.part2()); }}')
        put(w,'Day01.swift',source)
        put(w,'Main.swift',main)
        checked(COMPILED['Swift']+['Day01.swift','Main.swift','-o','solver'],w,timeout=55)
        return [['./solver']],'Call the posted asynchronous functions with the local text fixture',{'input.txt'}
    if lang=='Nim' and author=='p88h' and f['origin']=='pinned':
        return [[str(BASE/'helpers'/'nim-pinned')]],'Pinned published revision, stdin wrapper from the project comparison',set()
    if lang=='Nim' and author=='p88h' and 'input.ints' in source:
        helper=(BASE/'helpers'/'p88h-ints.nim').read_text()
        if 'proc ints*' not in helper:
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
    if lang == 'Intcode':
        bytecode = next((SOURCE/f['file'] for f in row['files'] if f['file'].endswith('--github-a.intcode')), None)
        if not bytecode:
            raise FileNotFoundError('The author’s assembled Intcode program is missing')
        data = bytecode.read_text().strip()
        if not re.fullmatch(r'-?\d+(?:,-?\d+)*', data):
            raise ValueError('Invalid assembled Intcode program')
        put(w, 'day1.intcode', data)
        runner = (BASE/'helpers'/'intcoderun.linq').read_text().split('</Query>', 1)[1]
        runner = runner.replace('void Main(string[] argv)', 'void Run(string[] argv)')
        runner = runner.replace('const bool TRACE_INPUT = true;', 'const bool TRACE_INPUT = false;')
        put(w, 'Runner.cs', """
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Collections.Concurrent;
using System.Collections.Immutable;
using System.Globalization;
using System.Diagnostics;
using System.Text;
using System.Threading.Tasks;
using memval_t = System.Int64;
class Runner {
    public static void Main(string[] args) => new Runner().Run(args);
""" + runner + """
}
static class Util {
    public static void Break() => throw new InvalidOperationException("Intcode breakpoint");
    public static string RawHtml(string text) => text;
    public static string CurrentQueryPath => Path.GetFullPath("Runner.cs");
}
static class Display {
    public static void Dump<T>(this T value, string label = "") { }
}
""")
        csc = sdk/'Roslyn'/'bincore'/'csc.dll'
        ref_args = [f'-r:{f}' for f in sorted(refs.glob('*.dll'))]
        checked([str(DOTNET), str(csc), '-nologo', '-optimize+', '-define:CMD', '-out:solver.dll',
                 *ref_args, 'Runner.cs'], w, timeout=45)
        put(w, 'solver.runtimeconfig.json', runtime)
        return [[str(DOTNET), 'solver.dll', 'day1.intcode', '-']], \
               'Run the assembled program with the author’s Intcode VM and a .NET console entry point', set()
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
            note = 'Use the published Prelude and its two part flags with local input'
        elif author == 'r_so9':
            code = 'let input = System.IO.File.ReadLines("input.txt")\n' + code
            code += '\nprintfn "%d\\n%d" part1 part2\n'
            paths = [put(w, 'Program.fs', code)]
            args = []
            note = 'Bind the input lines and print the published values'
        elif author == 'mvorber':
            code = code.replace('    open AOC.Misc','').split('    let solve:')[0]
            code = code.replace('let part1 = f Seq.sortByDescending','let part1 (ids: int seq) = f Seq.sortByDescending ids')
            code = code.replace('let part2 = f Seq.sortBy','let part2 (ids: int seq) = f Seq.sortBy ids')
            main = ('let data=System.IO.File.ReadLines("input.txt") |> Seq.map int\n'
                    'printfn "%d\\n%d" (AOC.Day1.part1 data) (AOC.Day1.part2 data)\n')
            paths = [put(w,'Day01.fs',code),put(w,'Program.fs',main)]
            args = []
            note = 'Call the posted part functions with the local fixture'
        elif author == 'giacomo_hb' and len(src) == 3:
            glue = ('namespace Library.Day1\nmodule Utils =\n'
                    '    let toInt (s: string) = match System.Int32.TryParse s with true,v -> Some v | _ -> None\n')
            main = ('let data = System.IO.File.ReadAllText("input.txt")\n'
                    'printfn "%d\\n%d" (Library.Day1.Part1.solve data) (Library.Day1.Part2.solve data)\n')
            paths = [put(w,'Utils.fs',glue),*[
                put(w,f,data) for f,data in zip(('Common.fs','Part1.fs','Part2.fs'),src)
            ],put(w,'Program.fs',main)]
            args = []
            note = 'Call the two posted parts with their shared solver and integer parser'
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
        if author == 'POGtastic':
            return [[str(DOTNET), 'solver.dll', part, *args] for part in ('-p1','-p2')], note, names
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
        'encse': ('namespace AdventOfCode.Y2026.Day01; public interface Solver {}'
            ' public sealed class ProblemNameAttribute(string name) : Attribute {}',
            'var p=new AdventOfCode.Y2026.Day01.Solution(); var s=File.ReadAllText("input.txt").TrimEnd();'
            ' Console.WriteLine(p.PartOne(s)); Console.WriteLine(p.PartTwo(s));'),
        'andrewsredditstuff': ('namespace Advent; public abstract class Day {'
            ' public string[] Inputs = []; public bool Part1; public int Output; public abstract void DoWork(); }',
            'var p=new Advent2026.Day01{Inputs=File.ReadAllLines("input.txt")};'
            'p.Part1=true;p.DoWork();Console.WriteLine(p.Output);p.Part1=false;p.DoWork();Console.WriteLine(p.Output);'),
        'KindComrade': ('namespace Puzzles.Runner.Base; public interface IPuzzleSolver {}'
            ' public sealed class PuzzleAttribute(string title,int day,int year):Attribute {}'
            ' public interface ILinesInputReader { string[] Lines {get;} }'
            ' public interface IRunInfo { bool IsExample {get;} }'
            ' public sealed record Input(string[] Lines):ILinesInputReader;'
            ' public sealed record Run(bool IsExample):IRunInfo;',
            'using Puzzles.Runner.Base; var p=new Puzzles.Runner._2026.Day01(new Input(File.ReadAllLines("input.txt")),new Run(false));'
            'p.Init();Console.WriteLine(p.SolvePart1());Console.WriteLine(p.SolvePart2());'),
        'xiety666': ('namespace A2026.Problem01; public sealed class GeneratedTestAttribute<T>(T a,T b):Attribute {}'
            ' public static class Adapters { public static R Apply<T,R>(this T x,Func<T,R> f)=>f(x);'
            ' public static int Mul<T>(this IEnumerable<T> xs,Func<T,int> f)=>xs.Aggregate(1,(a,b)=>a*f(b)); }',
            'var input=File.ReadAllLines("input.txt");Console.WriteLine(A2026.Problem01.Solver.RunA(input));'
            'Console.WriteLine(A2026.Problem01.Solver.RunB(input));'),
        'ushahids': ('namespace AdventOfCode.Days.Day01; public interface ISolver {}'
            ' public sealed class DayAttribute(int day):Attribute {}',
            'var s=File.ReadAllText("input.txt").TrimEnd(); var p=new AdventOfCode.Days.Day01.Day01();'
            ' Console.WriteLine(p.PartOne(s)); Console.WriteLine(p.PartTwo(s));'),
    }
    note = 'Compile in Release mode with SDK imports and any needed entry point'
    for i, code in enumerate(src, 1):
        target = f'solver{i}'
        if author == 'HuibertJan_' and '[MethodImpl(' in code:
            idx = code.index('[MethodImpl(')
            methods = code[idx:].replace('public override string','public string')
            code = ('using System.Runtime.CompilerServices;\n'
                'var s = new Published(File.ReadAllText("input.txt"));'
                ' Console.WriteLine(s.Part1()); Console.WriteLine(s.Part2());\n'
                'sealed class Published(string Input) {\n' + methods + '\n}\n')
            note = 'Call the posted fixed-width solver from a local input file'
        if author == 'xiety666' and 'namespace' not in code:
            code = 'namespace A2026.Problem01; public static class Solver {\n' + code + '\n}\n'
        if author == 'Outrageous72' and 'static partial class' in code:
            methods = code[code.index('        int Part1('):]
            code = (
                'static partial class Aoc2026 { public static void Day1() {\n'
                'var input=File.ReadAllLines("input.txt");\n'
                'Console.WriteLine(Part1(input)); Console.WriteLine(Part2(input));\n'
                + methods + '\n'
                'static class InputExtensions { public static IEnumerable<int> ToInts(this string[] values)'
                '=>values.Select(int.Parse); }\n'
            )
            wrappers[author] = ('', 'Aoc2026.Day1();')
            note = 'Call the two posted C# parts with local input and emit results instead of input-specific assertions'
        if author == 'Outrageous72' and 'static partial class' not in code:
            code += ('\nvar data=File.ReadAllLines("input.txt");'
                     'Console.WriteLine(Aggregate(data,false));Console.WriteLine(Aggregate(data,true));'
                     'static class InputExtensions { public static IEnumerable<int> ToInts(this string[] values)'
                     '=>values.Select(int.Parse); }')
        sources = ['GlobalUsings.cs', put(w, f'Program{i}.cs', code)]
        names |= {'input.txt'}
        if author in wrappers:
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
    return commands, note, names

def portable_program(w, row, lang, files):
    author = row['author']
    sources = [safely_read(f, lang) for f in files]
    names = filenames(sources)
    commands = []
    note = 'Native runtime with shared inputs'
    for i, source in enumerate(sources, 1):
        target = f'solver{i}'
        if lang == 'PowerShell':
            source = source.replace('\u00a0', ' ')
            source = re.sub(r'\.\\(?=[a-zA-Z][a-zA-Z0-9_]*\.txt)', './', source)
            names.update(filenames([source]))
            if author in {'a_gizmo','ajf8729'}:
                names.add('d1p1_data.txt' if author == 'a_gizmo' else 'i.txt')
            if author == 'dantose':
                source = re.sub(r'\bgcb\b', 'Get-Content input.txt', source)
                note = 'Read the fixture from a file in place of the clipboard'
            if author == 'Marthurio':
                source = source.split('$true,$false |')[0]
                source += '\nSolve "input.txt" $true\nSolve "input.txt" $false\n'
                note = 'Call the posted solver once for each part'
            file = put(w, target+'.ps1', source)
            commands.append(['pwsh', '-NoLogo', '-NoProfile', '-NonInteractive', '-File', file.name])
        elif lang == 'Uiua':
            if author == 'Andreasnl':
                source = source.rstrip()+' &fras "input.txt"\n'
            if author == 'AllanTaylor314':
                source = '\n'.join(line for line in source.splitlines() if not line.startswith('$ '))
                source = '\n'.join(line for line in source.splitlines()
                                   if '⍣(' not in line and '$Part₁' not in line)
                source = '&fras "input.txt"\n'+source
            file = put(w, target+'.ua', source)
            args = ['input.txt'] if author == 'PandaParado' else []
            commands.append(['uiua', 'run', file.name, *args])
            note = 'Use the published stack program with a local input file'
        elif lang in {'Zig', 'Odin'}:
            if lang == 'Zig':
                file = put(w, target+'.zig', source)
                checked(['zig','build-exe',file.name,'-O','ReleaseFast',
                         '--cache-dir',str(w/'zig-cache'),'--global-cache-dir',str(WORK/'zig-cache'),
                         '-femit-bin='+target],w, timeout=60)
            else:
                if author == 'wildpigdey':
                    source = source.replace('package d1','package main',1)
                    source += ('\nmain :: proc() { data, _ := os.read_entire_file("input.txt", context.allocator);'
                               ' a,b := run(data); fmt.println(a); fmt.println(b) }\n')
                elif author == 'bmatcuk':
                    source = source.replace('../input.txt','input.txt')
                elif author == 'Daniel_Rybe':
                    source = source.replace('package day1','package main',1)
                    source = source.replace('import "../common"', 'import "core:os"')
                    source = re.sub(r'(?s)main :: proc\(\) \{.*?\n\}', '', source, count=1)
                    source += ('\nmain :: proc() { data, _ := os.read_entire_file("input.txt", context.allocator);'
                               ' part1(string(data)); part2(string(data)) }\n')
                file = put(w, target+'.odin', source)
                checked(['odin','build',file.name,'-file','-o:speed','-out:'+target],w, timeout=60)
            args = ['input.txt'] if lang == 'Zig' and 'args.vector[1]' in source else []
            if lang == 'Zig' and 'src/input/day1' in source:
                names.add('src/input/day1')
            commands.append(['./'+target,*args])
        elif lang == 'Java':
            compiler = 'javac'
            if author == 'abnew123':
                put(w,'DayTemplate.java','package src.meta; public class DayTemplate {}')
                put(w,'Day01.java',source)
                wrapper = ('import java.io.*; import java.util.*; import src.solutions.Day01;\n'
                    'class Runner { public static void main(String[] args) throws Exception { '
                    'for (boolean part : new boolean[]{true,false}) try (var in = new Scanner(new File("input.txt")))'
                    '{ System.out.println(new Day01().solve(part,in)); } } }\n')
                put(w,'Runner.java',wrapper)
                sources_java = ['DayTemplate.java','Day01.java','Runner.java']
                classname = 'Runner'
            elif author == 'ash30342':
                if not re.search(r'(?m)^package ',source):
                    raise ValueError('Use the linked Java class and its framework adapter')
                put(w,'Day01.java',source)
                wrapper = ('package nl.michielgraat.adventofcode2026; import java.io.*; import java.nio.file.*; import java.util.*;\n'
                    'public abstract class AocSolver { protected AocSolver(String filename) {}'
                    ' protected abstract String runPart1(List<String> lines);'
                    ' protected abstract String runPart2(List<String> lines); }\n')
                main = ('package nl.michielgraat.adventofcode2026.day01; import java.nio.file.*;\n'
                    'class Runner { public static void main(String[] args) throws Exception {'
                    ' var data=Files.readAllLines(Path.of("input.txt")); var day=new Day01("input.txt");'
                    ' System.out.println(day.runPart1(data)); System.out.println(day.runPart2(data)); } }\n')
                put(w,'AocSolver.java',wrapper)
                put(w,'Runner.java',main)
                sources_java = ['AocSolver.java','Day01.java','Runner.java']
                classname = 'nl.michielgraat.adventofcode2026.day01.Runner'
            elif author == 'cay_horstmann':
                # Replace the framework timing and example iteration with one call per part.
                source = source.replace('import static com.horstmann.adventofcode.Util.*;',
                    'import java.nio.file.*; import java.io.*; import java.util.*; import java.util.function.*;')
                source = source.split('void main()')[0]
                source += ('\nList<Integer> parseIntegers(String s) {'
                           ' return s.lines().map(String::trim).map(Integer::parseInt).toList(); }\n'
                           'void main() throws Exception { parse(Path.of("input.txt"));'
                           ' System.out.println(part1()); System.out.println(part2()); }\n')
                put(w,'Day1.java',source)
                sources_java = ['Day1.java']
                classname = 'Day1'
            else:
                classname = re.search(r'(?m)^(?:public )?class\s+(\w+)',source)
                if not classname:
                    raise ValueError('Java entry needs a main class')
                classname = classname[1]
                file = put(w,classname+'.java',source)
                sources_java = [file.name]
                package = re.search(r'(?m)^package\s+([\w.]+)',source)
                if package:
                    classname = package[1]+'.'+classname
            checked([compiler,'-d','.',*sources_java], w,timeout=55)
            jargs=['input.txt'] if author=='Competitive-Ant158' and 'args[0]' in source else []
            commands.append(['java','-XX:-UsePerfData','-cp','.',classname,*jargs])
            note = 'Compile with javac and use local input and framework glue'
        elif lang == 'Kotlin':
            if author == 'Falcon731':
                source = 'import java.io.File\n'+source+'\nfun main() = day1()\n'
            if author == 'clouddjr' and 'class Day01(' in source:
                source += ('\nfun main() { val d=Day01(java.io.File("input.txt").readLines().map(String::toInt));'
                           ' println(d.solvePart1()); println(d.solvePart2()); }\n')
            file = put(w, 'Main.kt', source)
            checked(['kotlinc','-J-Djava.io.tmpdir='+str(w/'tmp'),file.name,'-include-runtime','-d',target+'.jar'],w,timeout=60)
            commands.append(['java','-XX:-UsePerfData','-jar',target+'.jar'])
        elif lang == 'Clojure':
            if author == 'Gabe-tron':
                source += '\n(let [s (slurp "input.txt")] (println (part1 s)) (println (part2 s)))\n'
            elif author == 'NullT3rminated':
                source = "(require '[clojure.string :as str])\n"+source
                source = re.sub(r'(?m)^\(def day1-parsed-e .*\n','',source)
                source += '\n(println (day1-solve-a day1-parsed))\n(println (day1-solve-b day1-parsed))\n'
            elif author == 'rjray':
                source = re.sub(r'(?s)\(ns\s+.*?\]\)\)',"(require '[clojure.string :as str])",source,count=1)
                source = source.replace('u/parse-out-longs', '(fn [input] (map parse-long input))')
                source += '\n(let [s (str/split-lines (slurp "input.txt"))] (println (part-1 s)) (println (part-2 s)))\n'
            elif author == 'Mission-Patience-854':
                source = "(require '[clojure.string :as string])\n(println "+source.replace('(util/puzzle-input :real)','(slurp "input.txt")')+')\n'
            elif author == 'jaspingrobus':
                source = "(require '[clojure.string :as str])\n(println "+source+")\n"
            file = put(w,target+'.clj',source)
            commands.append(['bb',file.name])
            note = 'Babashka with the posted functions and local input'
        elif lang in {'Common Lisp', 'Lisp'}:
            if author == 'raevnos' and 'vector-of-hash-table' in source and 'read-input' in source:
                source = '(require :asdf)\n'+source+'\n(day-1 (read-input "input.txt"))\n'
            elif author == 'Lispwizard':
                source += ('\n(let ((input (uiop:read-file-string "input.txt")))'
                           ' (print (aoc2026-01-part1 input)) (print (aoc2026-01-part1 input t)))\n')
                source = '(require :asdf)\n'+source
            file = put(w,target+'.lisp',source)
            commands.append(['sbcl','--noinform','--no-userinit','--script',file.name])
        elif lang == 'Elixir':
            if not re.search(r'(?m)^defmodule',source):
                source = 'defmodule Submitted do\n'+source+'\nend\n'
                if not re.search(r'(?m)^def part2',sources[i-1]):
                    source += 'IO.puts(Submitted.part1(File.read!("input.txt")))\n'
                else:
                    source += ('s = File.read!("input.txt")\n'
                               'IO.puts(Submitted.part1(s))\nIO.puts(Submitted.part2(s))\n')
            elif author == 'Jiro_':
                source += ('\ns = File.stream!("input.txt")\n'
                           'IO.puts(Day01.part1(s))\nIO.puts(Day01.part2(s))\n')
            elif author == 'Aggravating_You3212':
                source = source.replace('String.split(file, "\\n")','String.split(file, "\\n", trim: true)')
                source += '\nIO.puts(DayOne.run("input.txt"))\nIO.puts(DayOne.run_2("input.txt"))\n'
            f = put(w,target+'.exs',source)
            commands.append(['elixir',f.name])
        elif lang == 'Scala':
            scala = shutil.which('scalac')
            if not scala:
                raise FileNotFoundError('Scala 3 compiler')
            lib = Path(scala).resolve().parent.parent/'lib'
            jars = sorted((lib.parent/'maven2').rglob('*.jar'))
            compiler = os.pathsep.join(map(str,jars))
            runtime = os.pathsep.join(str(f) for f in jars if
                f.name.startswith(('scala3-library_3-','scala-library-')))
            name = re.search(r'(?m)^object (Day1_p[12])\s*\{',source)
            if not name:
                raise ValueError('Scala framework imports need an offline adapter')
            name = name[1]
            file = put(w,name+'.scala',source)
            checked(['java','-XX:-UsePerfData','-cp',compiler,
                     'dotty.tools.dotc.Main','-classpath',runtime,'-d','.',file.name],w,timeout=45)
            commands.append(['java','-XX:-UsePerfData','-cp','.'+os.pathsep+runtime,name])
        elif lang == 'SQL':
            if author == 'ssnoyes':
                source = ('CREATE TABLE day01 (id INTEGER);\n.mode csv\n.import input.txt day01\n'
                          '.mode list\n'+source)
                commands.append(['/usr/bin/sqlite3','-bail',':memory:','.read solver.sql'])
                note = 'Load the fixture into the declared SQLite table and run the posted query'
            elif author == 'sour-salty-umami':
                # Supply the known headerless integer stream to the posted DuckDB queries.
                source = source.replace("sep=''", "sep='', header=false")
                commands.append(['duckdb','-no-stdin','-csv','-noheader',':memory:','-f','solver.sql'])
                note = 'DuckDB with a headerless input file'
            elif author == 'Interesting_Gap_6960':
                source = source.replace('header = true','header = false').replace('),\nSELECT',')\nSELECT')
                commands.append(['duckdb','-no-stdin','-csv','-noheader',':memory:','-f','solver.sql'])
                note = 'Load the known headerless integer stream and remove a trailing CTE comma'
            else:
                return None
            put(w,'solver.sql',source)
        else:
            runner = {'R':['Rscript','--vanilla'], 'Scheme':['csi','-s'],
                      'Racket':['racket'], 'Raku':['raku'], 'PHP':['php'],
                      'Vim':['vim','-Nu','NONE','-n','-es','-S'],
                      'Forth':['gforth'], 'Prolog':['swipl','-q','-s']}
            if lang == 'R' and os.environ.get('R_HOME'):
                runtime = Path(os.environ['R_HOME'])/'bin/exec/R'
                if runtime.is_file():
                    runner[lang] = [str(runtime),'--no-save','--no-restore','--slave','--file']
            if lang == 'R' and author == 'flwyd' and 'part1 <- function' in source:
                source = source.split('DAY_NAME <-')[0]
                source += '\nlines <- readLines("input.txt")\ncat(part1(lines),part2(lines),sep="\\n")\n'
            file = put(w,target+Path(files[i-1]['file']).suffix,source)
            if lang == 'R' and '--file' in runner[lang]:
                commands.append(runner[lang][:-1]+['--file='+file.name])
            else:
                args = ['--','input.txt'] if lang == 'Prolog' else []
                commands.append(runner[lang]+[file.name,*args])
    if any(not cmd[0].startswith('.') and shutil.which(cmd[0]) is None for cmd in commands):
        missing = [cmd[0] for cmd in commands if not cmd[0].startswith('.') and shutil.which(cmd[0]) is None]
        raise FileNotFoundError(', '.join(dict.fromkeys(missing)))
    return commands,note,names

PORTABLE = {'PowerShell','Uiua','Zig','Odin','Java','Kotlin','Clojure','Common Lisp',
            'Lisp','R','Scheme','Racket','Raku','PHP','Vim','Forth','Prolog','SQL','Elixir','Scala'}

def prepare(w,row,lang,files):
    recovered = recovered_program(w,row,lang,files,sys.modules[__name__])
    if recovered:
        return recovered
    framework = {'Python':python_framework,'Rust':rust_framework}.get(lang)
    if framework:
        adapted = framework(w,row,files)
        if adapted:
            return adapted
    special=fallback_boilerplate(w,row,lang,files)
    if special:
        return special
    if lang in {'C#', 'F#', 'Intcode'}:
        return dotnet_runner(w, row, lang, files)
    if lang in PORTABLE:
        program = portable_program(w, row, lang, files)
        if program:
            return program
    if lang=='Haskell':
        if not GHC.exists():
            raise FileNotFoundError('GHC')
        return haskell_compile(w,row,files)
    src=[safely_read(f,lang) for f in files]
    commands=[]; notes=[]; paths=filenames(src)
    for index,source in enumerate(src,1):
        ext=Path(files[index-1]['file']).suffix
        if lang == 'C' and ext == '.txt':
            ext = '.c'
        if lang in RUNNERS:
            if lang=='Ruby' and row['author']=='tedchs':
                source = source.split("ruby -e '", 1)[1].rsplit("' input.txt", 1)[0]
            if lang=='Ruby' and row['author']=='ceochronos':
                source += '\nputs Day01.Part01("input.txt", false), Day01.Part02("input.txt", false)\n'
            if lang=='Ruby' and row['author']=='SleepingInsomniac':
                source = 'input = File.open("input.txt")\nputs(\n'+source+'\n)\n'
            if lang=='Python':
                source,note=python_wrapper(source,row['author'])
                if note:
                    notes.append(note)
            if lang=='Perl':
                out=f'program{index}.pl'
                # -E enables say for one-liners but not scripts.
                put(w,out,'use feature "say";\n'+source)
                command=['perl' if row['author']=='muthm59' else '/usr/bin/perl',out]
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
            if lang == 'JavaScript' and row['author']=='Due_Scar_5134' and 'export function part2' in source:
                put(w,'solver.mjs',source)
                put(w,'main.mjs','import fs from "node:fs";import {part1,part2} from "./solver.mjs";'
                    'let input=fs.readFileSync(0,"utf8").trimEnd();console.log(part1(input));console.log(part2(input));')
                commands.append(['node','main.mjs'])
                notes.append('Call the exported solver functions on the local input')
                continue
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
            if lang == 'C++' and row['author'] in {'christianqchung','Ok_Preference_4740'}:
                source = ('#include <algorithm>\n#include <fstream>\n#include <functional>\n'
                          '#include <iostream>\n#include <map>\n#include <print>\n'
                          '#include <ranges>\n#include <string>\n#include <vector>\n' + source)
            if lang == 'C++' and row['author'] == 'biggy-smith':
                source = re.sub(r'(?s)\bvoid main\(\).*$', '', source)
                source += ('\nint main() { auto data=load_input("input.txt");'
                           ' std::cout << process(data,true) << "\\n" << process(data,false) << "\\n"; }\n')
                notes.append('Call the posted solver on the shared file with each part flag')
            if lang == 'C' and row['author'] == 'Fenomorf':
                source = re.sub(r'printf\("%d\\n", (num(?:Top|Bottom)1 \*)',
                                r'printf("Answer 1: %d\\n", \1', source)
                notes.append('Label the final product while preserving the diagnostic output')
            if lang == 'OCaml' and row['author'] == 'dijotal':
                source = ('module Common = struct let slurp_lines name = In_channel.with_open_text name In_channel.input_lines end\n'
                          +source+'\nlet () = print_int (d1p1 "input.txt")\n')
            # An input embedded at compile time cannot serve both shared fixtures.
            put(w,out,source)
            target=f'solver{index}'
            compiler = COMPILED[lang]
            if lang == 'C++' and row['author'] == 'christianqchung':
                compiler = ['g++-16','-std=c++23','-O3','-mcpu=apple-m1']
                notes.append('GCC 16 with the missing standard-library includes')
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

def execute(commands,w,payload,with_arg=False,measure=False,peak_memory=False):
    values=[];metric=0
    for cmd in commands:
        args=cmd+(['input.txt'] if with_arg else [])
        buffer_output = w/'answers.txt' if Path(cmd[0]).name == 'vim' and 'keystrokes' in cmd else None
        if buffer_output:
            buffer_output.unlink(missing_ok=True)
        code,out,err,sample=run(args,w,payload,measure=measure,peak_memory=peak_memory,
                                discard_stdout=bool(buffer_output))
        metric = max(metric, sample) if peak_memory else metric + sample
        if code:
            raise RuntimeError(err[-600:].strip() or out[-400:].strip() or f'run exit {code}')
        display = buffer_output.read_text() if buffer_output else (err if Path(cmd[0]).name == 'uiua' else out)
        values.extend(output_values(display))
    return tuple(values),metric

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


def failure_kind(error):
    if isinstance(error, TimeoutExpired):
        return 'timeout'
    if isinstance(error, FileNotFoundError):
        return 'runtime or local file missing'
    if isinstance(error, SyntaxError):
        return 'source syntax'
    if isinstance(error, ValueError):
        return 'adapter or dependency required'
    return 'build or process error'

def verify_job(task,inputs,wants,run_dir):
    index,row,language,variant,files=task
    r=dict(id=row['id'],author=row['author'],language=language,variant=variant,
           permalink=row['permalink'],files=[f['file'] for f in files],
           loc=sum(f['nonblank_loc'] for f in files),bytes=sum(f['bytes'] for f in files),
           followup_comments=row['replies'])
    w=run_dir/f'program-{index:03}'
    w.mkdir(exist_ok=True)
    (w/'tmp').mkdir(exist_ok=True)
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
            if 'fixed-width solver' in note:
                if name=='example':
                    # The posted fixed-width parser expects exactly four bytes
                    # per ID. Keep the example counts and shift IDs to its domain.
                    payload=b''.join(str(int(n)+100).encode()+b'\n' for n in payload.splitlines())
                    expected=answer(payload)
                    fixture_used[name]='three-digit version of example'
                    allowed.discard(name)
                assert all(len(line)==3 and line.isdigit() for line in payload.splitlines())
            if language == 'Vim' and row['author'] == 'Smylers' and name == 'example':
                # The posted macro needs IDs between the two result triplets.
                payload = payload.rstrip(b'\n') + b'\n' + b'101\n'*7 + b'102\n'*8 + b'103\n'*9
                expected = answer(payload)
                fixture_used[name] = 'example extended by three IDs with distinct higher counts'
                allowed.discard(name)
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
                r.setdefault('run_failure_kinds', {})[name] = failure_kind(error)
        reverse = all(observed.get(k) == v[::-1] for k, v in wants.items())
        if reverse:
            r['adapter'] += '; read the verified least-first output order'
            r['validation']={k:'pass' for k in inputs}
        if set(r['validation'].values())=={'pass'}:
            r.update(status='verified',samples_ms={k:[] for k in inputs if k in allowed},with_input_arg=use_arg,
                     validation_fixture_overrides=fixture_used)
            return r,[(cmds,w,paths,use_arg,reverse)]
        r.update(status='one_answer' if r.get('one_part') else 'validation_failed')
        for part in (0, 1):
            if all(observed.get(k) == (v[part],) for k, v in wants.items()):
                r['verified_part'] = part + 1
                return r, [(cmds, w, paths, use_arg, False)]
    except (OSError,RuntimeError,ValueError,TimeoutExpired,SyntaxError) as error:
        r.update(status='adapter_or_build_needed',reason=str(error)[-900:],
                 failure_kind=failure_kind(error))
    return r,None

def measure_memory(jobs, inputs, wants, rounds, rng):
    """Run a separate answer-checked peak RSS pass for the timed variants."""
    for row, _ in jobs:
        row['peak_rss_samples_bytes'] = {}
        row['median_peak_rss_bytes'] = {}
        row['memory_failed_fixtures'] = []
    for name, payload in inputs.items():
        active = [(row, group) for row, group in jobs if name in row['median_ms']]
        for row, group in active:
            for _, _, paths, _, _ in group:
                setup(paths, payload)
            row['peak_rss_samples_bytes'][name] = []
        for _ in range(rounds):
            for row, group in rng.sample(active, len(active)):
                try:
                    values = ()
                    peak = 0
                    for commands, cwd, _, with_arg, reverse in group:
                        part, sample = execute(commands,cwd,payload,with_arg,peak_memory=True)
                        values += part[::-1] if reverse else part
                        peak = max(peak, sample)
                    if values != wants[name]:
                        raise ValueError('Answers differ during the memory pass')
                    row['peak_rss_samples_bytes'][name].append(peak)
                except (ValueError, RuntimeError, TimeoutExpired, OSError):
                    row['memory_failed_fixtures'].append(name)
                    row['peak_rss_samples_bytes'].pop(name, None)
                    active.remove((row, group))
        for row, _ in active:
            row['median_peak_rss_bytes'][name] = median(row['peak_rss_samples_bytes'][name])
        print(name,'memory samples',len(active),'variants',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=15)
    p.add_argument('--memory-rounds',type=int,default=3)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--languages',nargs='+')
    p.add_argument('--authors',nargs='+')
    p.add_argument('--validation-only',action='store_true')
    p.add_argument('--suffix',default='')
    opts=p.parse_args()
    if opts.rounds < 1 or opts.memory_rounds < 0:
        p.error('Use at least one timing round and a nonnegative number of memory rounds')
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    # Linkers may write larger artifacts before any execution is timed.
    resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024*1024,128*1024*1024))
    inputs={k:(WORK/(k+'.txt')).read_bytes() for k in ('example','puzzle')}
    wants={k:answer(v) for k,v in inputs.items()}
    inv=json.loads((BASE/'archive-inventory.json').read_text())
    inventory=list(variants(inv))
    tasks=[(i,*e) for i,e in enumerate(inventory)
           if (not opts.languages or e[1] in opts.languages)
           and (not opts.authors or e[0]['author'] in opts.authors)]
    rows=[];jobs=[];parts=defaultdict(dict)
    run_dir = Path(tempfile.mkdtemp(prefix='day01-',dir=WORK))
    out=WORK/('expanded-timings'+opts.suffix+'.json')
    print('Checking',len(tasks),'candidate variants',flush=True)
    with ThreadPoolExecutor(max_workers=opts.workers) as workers:
        for row,job in workers.map(lambda t:verify_job(t,inputs,wants,run_dir),tasks):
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
    if not opts.languages and not opts.authors:
        control=Path(os.environ.get('AOC_DAY1_MECH_CONTROL',BASE/'helpers'/'mech-both'))
        if control.exists():
            w=run_dir/'mech-control'
            w.mkdir(exist_ok=True)
            (w/'tmp').mkdir(exist_ok=True)
            cmd=[[str(control)]]
            for k,v in inputs.items():
                seen,_=execute(cmd,w,v)
                if seen!=wants[k]:
                    raise ValueError(('Mech control',k,wants[k],seen))
            source=(BASE/'helpers'/'mech-both.mec').read_bytes()
            r=dict(id='local-mech',author='Mech',language='Mech',variant='both.mec thin AOT',
                   permalink=None,files=['mech-both.mec'],adapter='Cranelift standalone thin host',
                   invocations=1,loc=sum(bool(l.strip()) for l in source.splitlines()),bytes=len(source),
                   binary_sha256=sha256(control.read_bytes()).hexdigest(),
                   status='verified',validation={k:'pass' for k in inputs},samples_ms={k:[] for k in inputs})
            rows.append(r)
            jobs.append((r,[(cmd,w,[],False,False)]))
    print('Verified',len(jobs),'of',len(rows),flush=True)
    def save():
        data=dict(rounds=opts.rounds if not opts.validation_only else 0,
                 memory_rounds=opts.memory_rounds if not opts.validation_only else 0,
                 memory_metric='Maximum resident set size from wait4, in bytes',
                 host=os.uname().sysname+' '+os.uname().release+' '+os.uname().machine,
                 window='launch to exit with blocking child wait', inputs={k:dict(bytes=len(v),sha256=sha256(v).hexdigest(),
                 count=len(v.splitlines()),answers=wants[k]) for k,v in inputs.items()},
                 variants=rows)
        out.write_text(json.dumps(data,indent=2)+'\n')
    save()
    if opts.validation_only:
        return
    resource.setrlimit(resource.RLIMIT_FSIZE,(25*1024*1024,25*1024*1024))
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
    if opts.memory_rounds:
        measure_memory(ongoing, inputs, wants, opts.memory_rounds, rng)
        save()
if __name__=='__main__':
    main()
