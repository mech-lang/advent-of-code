"""Offline launch and fixture adapters for recovered Day 1 submissions."""

from pathlib import Path
import os
import re
import shlex
import shutil
import sys
import textwrap


def roc_program(w, row, files, bench):
    platform = os.environ.get('AOC_DAY1_ROC_PLATFORM')
    if not platform:
        raise FileNotFoundError('Set AOC_DAY1_ROC_PLATFORM to the local basic-cli main.roc')
    source = bench.safely_read(files[0], 'Roc')
    fixture_import = re.compile(r'^import "[^"]+" as (\w+)\s*:\s*Str\s*$', re.MULTILINE)
    inputs = [name for name in fixture_import.findall(source) if name != 'test_input']
    if len(inputs) != 1 or not re.search(r'^main! = \|[^|]+\| \{$', source, re.MULTILINE):
        return None
    source = fixture_import.sub('', source)
    source = re.sub(r'^(main! = \|[^|]+\| \{)$',
                    rf'\1\n    {inputs[0]} = Str.from_utf8(Stdin.read_to_end!()?)?',
                    source, count=1, flags=re.MULTILINE)
    relative_platform = os.path.relpath(Path(platform).resolve(), w)
    header = f'app [main!] {{ pf: platform "{relative_platform}" }}\nimport pf.Stdin\n'
    if 'echo!(' in source:
        header += 'import pf.Stdout\necho! = |line| {\n    _ = Stdout.write!(line)\n    {}\n}\n'
    note = 'Roc LLVM speed build with basic-cli runtime stdin and stdout'
    if row['author'] == 'Dense-Virus-1692':
        source = re.sub(r'^(\s*)echo!\(part2\(', r'\1Stdout.line!(part1(data.trim()).to_str())?\n\1echo!(part2(',
                        source, count=1, flags=re.MULTILINE)
        note += '; call the published Part 1 function as well'
    bench.put(w, 'solver.roc', header + source)
    flags = []
    if http := os.environ.get('AOC_DAY1_ROC_HTTP'):
        url = re.search(r'http: "(https://[^"]+)"', Path(platform).read_text())
        if url:
            flags = ['--replace-dep', url[1], str(Path(http).resolve())]
    bench.checked(['roc', 'build', 'solver.roc', '--opt=speed', '--output=solver', '--jobs=2', *flags],
                  w, timeout=90)
    return [['./solver']], note, set()


def sql_program(w, row, files, bench):
    source = bench.safely_read(files[0], 'SQL')
    author = row['author']
    if author == 'skazhy':
        source = re.sub(r'(?ms)^DO \$\$.*?END \$\$;', '', source)
        source = re.sub(r'(?m)^\\copy[^\n]*',
                        "COPY aoc2026_1 FROM 'input.txt' (FORMAT csv, HEADER false);", source)
        note = 'DuckDB fixture import and built-in product aggregate with the posted SQL queries'
    else:
        table, field, columns = (('day01_puzzle01', 'id_num', 'frequency, id') if author == 'WinterSith'
                                 else ('d11', 'id', 'id, frequency'))
        source = re.sub(r'(?m)--[^\n]*', '', source).strip().rstrip(';')
        source = f"""CREATE TABLE {table} ({field} INTEGER);
COPY {table} FROM 'input.txt' (FORMAT csv, HEADER false);
WITH ranked({columns}) AS ({source}),
ids AS (SELECT list(id ORDER BY frequency) AS ordered FROM ranked)
SELECT list_aggregate(ordered[-3:], 'product')::BIGINT,
       list_aggregate(ordered[:3], 'product')::BIGINT FROM ids;
"""
        note = 'DuckDB fixture schema; multiply the IDs at each end of the posted ranked result'
    bench.put(w, 'solver.sql', source)
    return [['duckdb', '-no-stdin', '-csv', '-noheader', ':memory:', '-f', 'solver.sql']], note, {'input.txt'}


def gleam_program(w, row, files, bench):
    packages = os.environ.get('AOC_DAY1_GLEAM_PACKAGES')
    if not packages:
        raise FileNotFoundError('Set AOC_DAY1_GLEAM_PACKAGES to the staged offline packages')
    source = bench.safely_read(files[0], 'Gleam')
    author = row['author']
    if author == 'favorite_stuff':
        imports = ['dict.{type Dict}', 'function', 'int', 'io', 'list', 'option',
                   'order.{type Order}', 'pair', 'result', 'string']
        prelude = ''.join(f'import gleam/{module}\n' for module in imports) + 'import simplifile\n'
        source = prelude + re.sub(r'(?m)^(\s*)echo (part_\w+\(nums\))$',
                                  r'\1io.println(int.to_string(\2))', source)
    elif author == 'Yaaaaaaaaaaaat':
        source = source.replace('pub fn main() -> Nil', 'fn solve(descending: Bool) -> Nil')
        source = source.replace('|> list.reverse()', '|> order_values(descending)')
        source = source.replace('io.println("Result:  " <> result)', 'io.println(result)')
        source += """
fn order_values(values: List(a), descending: Bool) -> List(a) {
  case descending {
    True -> list.reverse(values)
    False -> values
  }
}

pub fn main() {
  solve(True)
  solve(False)
}
"""
    else:
        return None
    bench.put(w, 'src/solver.gleam', source)
    package_root = Path(packages).resolve()
    bench.put(w, 'gleam.toml', f"""name = "day1"
version = "0.1.0"
target = "javascript"

[dependencies]
gleam_stdlib = {{ path = "{package_root/'gleam-stdlib'}" }}
simplifile = {{ path = "{package_root/'simplifile'}" }}
filepath = {{ path = "{package_root/'filepath'}" }}
""")
    bench.checked(['gleam', 'build', '--target', 'javascript'], w, timeout=45)
    return [['node', '--input-type=module', '-e',
             'import {main} from "./build/dev/javascript/day1/solver.mjs"; main();']], \
           'Compile the submitted Gleam functions to JavaScript with local library packages', bench.filenames([source])


def lean_program(w, row, files, bench):
    lean = os.environ.get('AOC_DAY1_LEAN')
    if not lean:
        raise FileNotFoundError('Set AOC_DAY1_LEAN to the Lean compiler executable')
    source = bench.safely_read(files[0], 'Lean 4')
    author = row['author']
    source_files = ['solver.c']
    lean_cmd = ['/usr/bin/env', 'LEAN_PATH='+str(w), lean]
    if author == 'daysleeperx':
        source = 'import Std.Data.HashMap\nopen Std\nlocal notation "ℕ" => Nat\n' + source
        source += """
def main : IO Unit := do
  let input ← IO.FS.readFile "input.txt"
  let numbers := input.splitOn "\\n" |>.filterMap String.toNat?
  IO.println (part1 numbers)
  IO.println (part2 numbers)
"""
    elif author == 'Sad_Listen_4414':
        helper = (bench.BASE/'helpers'/'lean-intascii.lean').read_text()
        bench.put(w, 'Aoc/Lib/IntAscii.lean', helper)
        bench.checked(lean_cmd + ['-o', 'Aoc/Lib/IntAscii.olean', '-c', 'intascii.c', 'Aoc/Lib/IntAscii.lean'],
                      w, timeout=90)
        source_files.append('intascii.c')
        source = re.sub(r'(?m)^import Aoc.Lib.Runner\s*$', '', source)
        source = re.sub(r'(?m)^def main.*$', '', source)
        source += """
def main : IO Unit := do
  let input ← IO.FS.readFile "input.txt"
  IO.println (Aoc.Y2026.Day01.part1 input)
  IO.println (Aoc.Y2026.Day01.part2 input)
"""
    bench.put(w, 'solver.lean', source)
    bench.checked(lean_cmd + ['-c', 'solver.c', 'solver.lean'], w, timeout=60)
    root = Path(lean).resolve().parent.parent
    library = root/'lib'/'lean'
    bench.checked(['clang', '-O3', '-I'+str(root/'include'), *source_files, '-L'+str(library),
                   '-Wl,-rpath,'+str(library), '-lleanshared', '-lInit_shared', '-o', 'solver'], w, timeout=60)
    return [['./solver']], 'Compile Lean through C with local input and prebuilt Lean runtime libraries', {'input.txt'}


def recovered_program(w, row, language, files, bench):
    """Provide a local entry point around the published source."""
    if language == 'Roc':
        return roc_program(w, row, files, bench)
    if language == 'SQL' and row['author'] in {'skazhy', 'WinterSith', 'varma_05'}:
        return sql_program(w, row, files, bench)
    if language == 'Gleam':
        return gleam_program(w, row, files, bench)
    if language == 'Lean 4':
        return lean_program(w, row, files, bench)
    author = row['author']
    if language == 'Scheme' and author == 'CowImaginary3155':
        runtime = os.environ.get('AOC_DAY1_GAUCHE')
        if not runtime:
            raise FileNotFoundError('Set AOC_DAY1_GAUCHE to the Gauche Scheme executable')
        source = bench.safely_read(files[0], language)
        helper = (bench.BASE/'helpers'/'aoc-scheme.scm').read_text()
        bench.put(w, 'aoc.scm', helper)
        source = source.replace('(load "../aoc.scm")', '(include "aoc.scm")')
        source = source.replace('(load "input.scm")', """
(define input
  (call-with-input-file "input.txt"
    (lambda (port)
      (let read-ids ((ids '()))
        (let ((id (read port)))
          (if (eof-object? id) (reverse ids) (read-ids (cons id ids))))))))
""")
        imports = '(import (scheme base) (scheme file) (scheme read) (scheme write))\n'
        file = bench.put(w, 'solver.scm', imports + source)
        prefix = Path(runtime).resolve().parent.parent
        library = next(prefix.glob('share/gauche-*/[0-9]*/lib'), None)
        modules = next((prefix/'lib').glob('gauche-*/[0-9]*/aarch64-*'), None)
        flags = ['-I'+str(library)] if library else []
        if modules:
            flags.append('-A'+str(modules))
        return [[runtime, *flags, '-r7', file.name]], 'Load the author’s Scheme helper and read the local text fixture', {'input.txt'}
    if language == 'Vim' and author == 'Smylers':
        source = bench.safely_read(files[0], language)
        keys = {'Enter': '\r', 'Esc': '\x1b', 'Ctrl+V': '\x16', 'Ctrl+A': '\x01', 'Ctrl+R': '\x12'}
        script = ''.join(source.splitlines())
        for name, key in keys.items():
            script = script.replace(f'⟨{name}⟩', key)
        if '⟨' in script or '⟩' in script:
            raise ValueError('Unrecognized key notation')
        bench.put(w, 'keystrokes', script + '\x1b:silent w! answers.txt\r:qa!\r')
        command = ['/usr/bin/vim', '-Nu', 'NONE', '-i', 'NONE', '-n', '-N', '--not-a-term',
                   '-s', 'keystrokes', 'input.txt']
        return [command], 'Replay the posted Vim keystrokes and measure Vim directly', {'input.txt'}
    if author == 'musifter' and language in {'dc', 'Shell'}:
        source = bench.safely_read(files[0], language).strip()
        if language == 'dc':
            args = shlex.split(source)
            if len(args) == 3 and args[:2] == ['dc', '-finput'] and args[2].startswith('-e') and '<r' in args[2]:
                return [args, [*args[:2], args[2].replace('<r', '>r')]], \
                       'Run both comparison directions described by the author', {'input'}
        elif 'tail -3' in source:
            programs = [bench.put(w, f'part-{part}.sh', script)
                        for part, script in enumerate((source, source.replace('tail -3', 'head -3')), 1)]
            return [['/bin/sh', f.name] for f in programs], \
                   'Run both pipeline variants described by the author', {'input'}
    known = {
        'mendelmunkis', 'HAEC_EST_SPARTA', 'UseUnlucky3830', 'prince_jyggalag',
        'shmoodla', 'CEOnism', 'rjray', 'dantose', 'M4N14C', 'careyi4',
        'snubian', 'Jdup1n', 'Zymophilus', 'TimeCannotErase', 'muthm59',
        'UnixBashBoy', 'greycat70', 'Smylers', 'Foldzilla', 'dzecniv',
        'ywgdana', 'TheGarlicBreadstick1', 'Ok-Revenue-3059', 'ray10k', 'AYM123',
        'Competitive-Ant158', 'JoshuaBurg', 'TheScown', 'sim642', 'lluque8',
        'Lispwizard', 'Tipa16384', 'DeadlyRedCube', 'Thick-Ad-9170', 'DelightfulCodeWeasel', 'daic0r',
        'lonelyroom-eklaghor', 'Langston723', 'Busy-Contact-5133', 'Vim',
        'hugh_tc', 'AllanTaylor314', 'Mattasdqwe', 'Due-Mortgage-6854',
        'torohangupta', 'xelf', 'Freecelebritypics', 'ropecrawler',
        'dgkimpton', 'Alextopher', 'mazedlx', 'tuijnman', 'yieldtoben',
        '0rac1e', 'mschaap',
        'Slow-Assistance-4303', 'Teekomet', 'lunar_mycroft', 'izahariev96', 'DBSmiley', 'maitre_lld',
    }
    portable = {'Pascal', 'D', 'Crystal', 'Emacs Lisp', 'Goal', 'Ivy', 'Rockstar',
                'COBOL', 'Ada', 'Gleam', 'Racket', 'Easylang', 'APL', 'BQN', 'Forth',
                'Factor', 'Fuzion', 'J', 'Nilang', 'Tinsel', 'Quest'}
    if author not in known and language not in portable:
        return None

    snippets = [(bench.SOURCE/f['file']).read_text(encoding='utf-8-sig') for f in files]
    if any(bench.DANGEROUS.search(code) for code in snippets) and author != 'Jdup1n':
        return None
    names = bench.filenames(snippets) | {'input.txt'}
    if language == 'Rust' and author in {'ropecrawler', 'dgkimpton', 'lunar_mycroft', 'Alextopher'}:
        libraries = os.environ.get('AOC_DAY1_EXTRA_RUST_LIBS')
        if not libraries:
            raise FileNotFoundError('Set AOC_DAY1_EXTRA_RUST_LIBS to the pinned offline Rust libraries')
        helpers = bench.BASE/'helpers'
        if author == 'ropecrawler':
            source = re.sub(r'(?m)^(?:use aoc_runner_derive::.*;|#\[aoc(?:_generator)?\(.*\)\])\n', '',snippets[0])
            source += r"""
fn main() {
    let input = std::fs::read_to_string("input.txt").unwrap();
    let ids = parse_input(&input);
    println!("{}\n{}", part1(&ids), part2(&ids));
}
"""
            crates = ('aoc_parse',)
        elif author == 'dgkimpton' and 'pub fn aoc_algo(' in snippets[0]:
            pipe = (helpers/'dgkimpton-Pipe.rs').read_text()
            source = snippets[0].replace('use shared::Pipe;',pipe)
            source += r"""
fn main() {
    let input = std::fs::read_to_string("input.txt").unwrap();
    println!("{}\n{}", aoc_algo(false, &input), aoc_algo(true, &input));
}
"""
            crates = ('itertools','fxhash')
        elif author == 'Alextopher':
            # The upstream executable benchmarks and compares both functions.
            source = snippets[0].split('pub fn main()',1)[0]
            source = source.replace('use aoc::IterJunk;', 'mod iterstuff; use iterstuff::IterJunk;')
            source = source.replace('use aoc::{bench, input_str};','')
            bench.put(w,'iterstuff.rs',(helpers/'alextopher-iterstuff.rs').read_text())
            source += r"""
fn main() {
    let input = std::fs::read_to_string("input.txt").unwrap();
    let (part1, part2) = hashmap(&input);
    assert_eq!((part1, part2), sort_only(&input));
    println!("{}\n{}", part1, part2);
}
"""
            crates = ('rustc_hash',)
        elif author == 'lunar_mycroft' and len(snippets) == 2:
            bench.put(w,'part1.rs',snippets[0])
            bench.put(w,'part2.rs',snippets[1])
            bench.put(w,'counter.rs',(helpers/'lunar-counter.rs').read_text())
            source = r"""
extern crate self as common;
mod counter;
mod part1;
mod part2;
struct Puzzle {
    ids: Box<[u16]>,
}
fn main() {
    let input = std::fs::read_to_string("input.txt").unwrap();
    let ids: Box<[u16]> = input.split('\n').map(str::trim)
        .filter(|s| !s.is_empty()).map(|s| s.parse().unwrap()).collect();
    println!("{}\n{}", part1::process(Puzzle { ids: ids.clone() }), part2::process(Puzzle { ids }));
}
"""
            crates = ('itertools','tap')
        else:
            return None
        options = ['-L','dependency='+libraries]
        for crate in crates:
            matches = sorted(Path(libraries).glob(f'lib{crate}-*.rlib'))
            if len(matches) != 1:
                raise FileNotFoundError(f'Expected one built offline library for {crate}')
            options += ['--extern',f'{crate}={matches[0]}']
        file = bench.put(w,'recovered.rs',source)
        bench.checked(bench.COMPILED['Rust']+options+[file.name,'-o','recovered'],w)
        return [['./recovered']], 'Link the posted Rust solver with its dependencies and a local entry point', names

    if len(snippets) > 1 and language not in {'Pascal','Bash','Rockstar','Racket','Scala','COBOL'}:
        return None
    commands = []
    for i, source in enumerate(snippets, 1):
        target = f'recovered{i}'
        if language == 'J':
            console = shutil.which('jconsole')
            if not console:
                raise FileNotFoundError('J console')
            file = bench.put(w, target + '.ijs', 'echo ' + source.strip() + '\nexit 0\n')
            return [[str(Path(console).resolve()), file.name]], 'Run the submitted J sentence as a file', names
        if language == 'Factor':
            factor = os.environ.get('AOC_DAY1_FACTOR')
            if not factor:
                raise FileNotFoundError('Set AOC_DAY1_FACTOR to the Factor VM executable')
            if author == 'AndydeCleyre':
                source = source.replace('vocab:aoc-2026/01/input.txt', 'input.txt')
                source = 'USING: memoize prettyprint ;\n' + source + '\npart1 .\npart2 .\n'
            file = bench.put(w, target + '.factor', source)
            cache_home = w/'factor-cache'
            (cache_home/'Library'/'Caches').mkdir(parents=True)
            return [['/usr/bin/env', 'CFFIXED_USER_HOME='+str(cache_home), factor, '-no-user-init',
                     str(file)]], 'Load the posted Factor vocabulary with local input', names
        if language == 'Fuzion':
            fuzion = os.environ.get('AOC_DAY1_FUZION')
            gc = os.environ.get('AOC_DAY1_FUZION_GC')
            if not fuzion or not gc:
                raise FileNotFoundError('Set AOC_DAY1_FUZION to fz and AOC_DAY1_FUZION_GC to the native Boehm GC prefix')
            (w/'gc').symlink_to(Path(gc).resolve(), target_is_directory=True)
            source = source.replace('io.stdin.read_lines!', 'io.stdin.read_lines')
            source = source.replace('.map l->l.parse_i64!', '.map (l -> (l.parse_i64).or_default(0))')
            source = source.replace('gs[k]! .count', '(gs[k].or_default((Sequence i64).empty)).count')
            source = source.replace('say "$part1:$part2"', 'say part1\n  say part2')
            file = bench.put(w, target + '.fz', source)
            bench.checked(['/usr/bin/env', 'JAVA_TOOL_OPTIONS=-Djava.io.tmpdir='+str(w/'tmp'),
                           fuzion, '-c', '-o=solver', '-CC=clang', '-CFlags=-O3 -Igc/include -Lgc/lib',
                           file.name], w, timeout=90)
            return [['./solver']], 'Compile the submitted Fuzion program through C with the 0.098 library spellings', names
        if language == 'Nilang':
            stdlib = os.environ.get('AOC_DAY1_NILANG_STDLIB')
            if not stdlib:
                raise FileNotFoundError('Set AOC_DAY1_NILANG_STDLIB to the upstream std/main.nl')
            file = bench.put(w, target + '.nl', source)
            return [['nilang', '--std-lib=' + stdlib, file.name]], 'Author’s Nilang interpreter and stdin', names
        if language == 'Tinsel':
            file = bench.put(w, target + '.tin', source)
            return [['tinsel', 'run', '--native', '--no-examples', '--input', 'input.txt', file.name]], \
                   'Author’s native Tinsel engine, compiling at launch', names
        if language == 'Quest':
            compiler = os.environ.get('AOC_DAY1_QUEST')
            if not compiler:
                raise FileNotFoundError('Set AOC_DAY1_QUEST to the upstream Quest bootstrap compiler')
            file = bench.put(w, target + '.quest', source)
            bench.checked([compiler, 'compile', str(file), '--build-dir', str(w/'quest-build'),
                           '-o', str(w/'solver')], w, timeout=90)
            return [['./solver']], 'Build a native executable with the upstream Quest bootstrap', names
        if language == 'Raku' and author in {'0rac1e', 'mschaap'}:
            if author == '0rac1e':
                source = 'say ' + source.lstrip()
            else:
                source = "my $inputfile = 'input.txt'.IO;\n" + source
            file = bench.put(w, target + '.raku', source)
            return [['raku', file.name]], 'Bind the shared input file and print the submitted result', names
        if language == 'C' and author in {'mendelmunkis','ywgdana'}:
            source = source.replace('day 1 part ', 'Part ')
            file = bench.put(w,target+'.c',source)
            bench.checked(bench.COMPILED[language]+[file.name,'-o',target],w)
            if author=='mendelmunkis':
                commands.extend([['./'+target,str(part),'input.txt'] for part in (1,2)])
            else:
                commands.append(['./'+target])
        elif language == 'Python':
            names.add('input.txt')
            if author == 'hugh_tc':
                source = 'from math import prod\n' + source
                source = source.replace('print(t.most_common(3))',
                                        'print(prod(key for key, _ in t.most_common(3)))')
                source = source.replace('print(t.most_common()[-3:])',
                                        'print(prod(key for key, _ in t.most_common()[-3:]))')
                note = 'Multiply the three IDs in each list printed by the posted Counter'
            elif author == 'AllanTaylor314':
                names.add('inputs/2026/01.txt')
                target = '2026/01'
                note = 'Supply the published repository-relative fixture path'
            elif author == 'Mattasdqwe':
                source = textwrap.dedent(source)
                source += ('\nfrom math import prod\nentries = generate_entries()\n'
                           'print(prod(int(e.item_id) for e in entries[:3]))\n'
                           'print(prod(int(e.item_id) for e in entries[-3:]))\n')
                note = 'Call the published bucket ordering and multiply its three IDs at each end'
            elif author == 'Due-Mortgage-6854':
                start = source.index('for n in nums:')
                end = source.index('\n\nprint(', start)
                block = source[start:end].splitlines()
                indentation = (0, 4, 8, 4, 8, 12, 12, 8, 12, 12, 8)
                if len(block) != len(indentation):
                    return None
                source = (source[:start] + '\n'.join(' ' * depth + line.strip() for depth, line
                                                      in zip(indentation, block, strict=True)) + source[end:])
                note = 'Restore indentation to the posted Python loop'
            elif author == 'torohangupta':
                source = textwrap.dedent(source).replace(r'.split("\n")', '.splitlines()')
                source += '\nprint(part_1())\nprint(part_2())\n'
                note = 'Restore indentation, read lines with a trailing newline, and call both published functions'
            elif author == 'Teekomet' and 'from fileReader import' in source:
                helper = (bench.BASE/'helpers'/'teekomet-fileReader.py').read_text()
                if bench.DANGEROUS.search(helper):
                    return None
                bench.put(w,'fileReader.py',helper)
                source = re.sub(r'(?m)^sys.path.append\(.*\)\n','',source)
                note = 'Restore the linked input helper beside the published solver'
            elif author == 'xelf':
                libraries = os.environ.get('AOC_DAY1_PYTHON_LIBS')
                if not libraries:
                    raise FileNotFoundError('NumPy and pandas need the offline Day 1 Python libraries directory')
                source = (f'import sys\nsys.path.insert(0, {libraries!r})\n'
                          'import math\nfrom collections import Counter\nfilename = "input.txt"\n'
                          + ('import numpy as np\n' if 'np.loadtxt' in source else 'import pandas as pd\n') + source)
                note = 'Supply the local fixture and the imports used by the posted Python expression'
            else:
                return None
            file = bench.put(w,target+'.py',source)
            commands.append([sys.executable,file.relative_to(w).as_posix()])
        elif language == 'PHP' and author in {'mazedlx','tuijnman','yieldtoben'}:
            names.add('1.input')
            if author == 'mazedlx':
                source = ('<?php\n$input = rtrim(file_get_contents("input.txt"), "\r\n");\n'+source)
                source = re.sub(r'(?m)^echo ([^\n;]+);',r'echo \1, PHP_EOL;',source)
            file = bench.put(w,target+'.php',source)
            args = ['input.txt'] if '$argv[1]' in source else []
            commands.append(['php',file.name,*args])
            note = 'Run the published PHP solver with the local fixture and line-separated results'
        elif language == 'Go' and author == 'Busy-Contact-5133':
            source = source.replace('"fmt"', '"fmt"\n"os"',1)
            source = source.replace('var input string = ""','')
            source = source.replace('inputSplit := strings.Split(input, "\\n")',
                r'data, err := os.ReadFile("input.txt"); if err != nil { panic(err) }; '
                r'inputSplit := strings.Split(strings.TrimSpace(string(data)), "\n")')
            source = source.replace('m := nextMin(rst, counts)',r'choose := nextMin; '
                r'if len(os.Args) > 1 && os.Args[1] == "part1" { choose = nextMax }; '
                r'm := choose(rst, counts)')
            source = source.replace('fmt.Println(m)','')
            file = bench.put(w,target+'.go',source)
            bench.checked(bench.COMPILED['Go']+['-o',target,file.name],w)
            commands.extend([['./'+target,'part1'],['./'+target,'part2']])
            note = 'Feed the same fixture to the posted nextMax and nextMin selections'
        elif language == 'Go' and author == 'Slow-Assistance-4303':
            source = source.replace('package Day1','package main',1)
            source = source.replace('"AOC2026/Utils"','"os"\n"strings"',1)
            source = re.sub(r'(?s)\tlines, err :=.*?\n\tfreq :=',
                            '\tdata, err := os.ReadFile("input.txt"); if err != nil { panic(err) }\n'
                            '\tlines := strings.Fields(string(data))\n\tfreq :=',source)
            source = re.sub(r'(?s)\tfmt.Println\(Utils.Yellow.*?\n\t\}', '\tfmt.Println(ans)',source)
            source += '\nfunc main() { Part1(false); Part2(false) }\n'
            file = bench.put(w,target+'.go',source)
            bench.checked(bench.COMPILED['Go']+['-o',target,file.name],w)
            commands.append(['./'+target])
            note = 'Use local file I/O and call the two posted Go functions with submission disabled'
        elif language == 'Kotlin' and author in {'izahariev96','DBSmiley'}:
            if author == 'izahariev96':
                source = re.sub(r'(?m)^import (?:Task|readInput)\n','',source)
                source = source.replace('object Task01 : Task', 'object Task01')
                source = source.replace('override fun ', 'fun ')
                source = source.replace('readInput("_2026/01")', 'java.io.File("input.txt").readText().trimEnd()')
                source += '\nfun main() { println(Task01.partA()); println(Task01.partB()) }\n'
                note = 'Replace Kotlin framework input with local file input and call the two posted parts'
            elif 'FastReader' in source:
                source = re.sub(r'(?s)    val fastReader = .*?\n    }',
                                '    val ids = java.io.File(inputFilename).readLines().map(String::toInt)',source)
                source = re.sub(r'(?m)^    (?:val printer = .*|printer.end.*)\n','',source)
                source = source.replace('printer.printResults(part1Result, part2Result)',
                                        'println(part1Result); println(part2Result)')
                note = 'Provide a local reader and print both results from the posted Kotlin solver'
            else:
                return None
            file = bench.put(w,'Main.kt',source)
            bench.checked(['kotlinc','-J-Djava.io.tmpdir='+str(w/'tmp'),file.name,
                           '-include-runtime','-d',target+'.jar'],w,timeout=60)
            commands.append(['java','-XX:-UsePerfData','-jar',target+'.jar'])
        elif language == 'Rust' and author == 'Freecelebritypics':
            source += r"""
fn main() {
    let input = std::fs::read_to_string("input.txt").unwrap();
    let mut ids = input.lines().map(|id| id.parse::<u32>().unwrap());
    let first = ids.next().unwrap();
    let (min, max) = ids.fold((first, first), |(min, max), id| (min.min(id), max.max(id)));
    let ids = frequency_order(&input, min, max);
    println!("{}", ids.iter().rev().take(3).product::<u32>());
    println!("{}", ids.iter().take(3).product::<u32>());
}
"""
            file = bench.put(w,target+'.rs',source)
            bench.checked(bench.COMPILED['Rust']+[file.name,'-o',target],w)
            commands.append(['./'+target])
            note = 'Derive the posted function’s bounds and multiply the three IDs at each end'
        elif language == 'Ruby' and author=='HAEC_EST_SPARTA':
            source = re.sub(r'(?m)^require "util"\s*$', '',source)
            source += '\nids = Day01.parse(File.read("input.txt"))\nputs Day01.part_one(ids), Day01.part_two(ids)\n'
            file=bench.put(w,target+'.rb',source)
            commands.append(['ruby',file.name])
        elif language == 'Julia':
            source = source.replace('sort(keys(counts),','sort(collect(keys(counts)),')
            source = source.replace('The answer to the part ', 'Part ').replace('The answer to part ', 'Part ')
            file = bench.put(w,target+'.jl',source)
            cmd=['julia','--startup-file=no','--history-file=no',file.name]
            if 'ARGS[1]' in source:
                cmd.append('input.txt')
            commands.append(cmd)
        elif language in {'JavaScript','TypeScript'}:
            if author=='CEOnism':
                source = re.sub(r'(?im)^\[language:.*\]\s*','',source,count=1)
                file = bench.put(w,target+'.mjs',source)
            elif author=='shmoodla':
                source = re.sub(r'(?m)^import.*readInput.*$',
                    'import fs from "node:fs/promises";\nconst readInput = (path: string) => fs.readFile(path,"utf8");',source)
                source = source.replace('rawInput.split', 'rawInput.trimEnd().split')
                source = source.replace('Part one:', 'Part 1:').replace('Part two:', 'Part 2:')
                file = bench.put(w,target+'.mts',source)
            else:
                return None
            commands.append(['node',file.name])
        elif language=='Clojure' and author=='rjray':
            source = re.sub(r'(?s)^\(ns.*?\]\)\)', '', source,count=1)
            source = '(require \'[clojure.string :as str])\n(defn parse-out-longs [input] (map parse-long input))\n'+source
            source = source.replace('u/parse-out-longs','parse-out-longs')
            source += '\n(let [s (str/split-lines (slurp "input.txt"))] (println (part-1 s)) (println (part-2 s)))\n'
            file=bench.put(w,target+'.clj',source)
            commands.append(['bb',file.name])
        elif language=='PowerShell' and author=='dantose':
            source = re.sub(r'\bgcb\b','Get-Content input.txt',source)
            source = source.replace('|group','|Group-Object').replace('|sort ','|Sort-Object ')
            source = source.replace('|select ','|Select-Object ').replace('|%{','|ForEach-Object {')
            file=bench.put(w,target+'.ps1',source)
            commands.append(['pwsh','-NoLogo','-NoProfile','-NonInteractive','-File',file.name])
        elif language=='R':
            source = 'options(digits=22, scipen=999)\n'+source
            if author=='Jdup1n':
                source = 'get_input <- function(...) paste(readLines("input.txt"), collapse="\\n")\n'+source
                source += '\ncat(solution1,solution2,sep="\\n")\n'
            elif author=='Zymophilus':
                source = re.sub(r'(?m)^((?:tail|head)\(freq,.*prod\(\))$',r'print(\1)',source)
            elif author=='snubian':
                source = re.sub(r'(?m)^(product_by_frequency\(d,.*\))$',r'print(\1)',source)
            else:
                source = re.sub(r'(?m)scan\(input_file\)', 'scan(input_file,quiet=TRUE)',source)
            file=bench.put(w,target+'.r',source)
            r_home=os.environ.get('R_HOME')
            executable=Path(r_home)/'bin/exec/R' if r_home else None
            if executable and executable.is_file():
                commands.append([str(executable),'--no-save','--no-restore','--slave','--file='+file.name])
            else:
                commands.append(['Rscript','--vanilla',file.name])
        elif language=='Perl' and author=='muthm59':
            file=bench.put(w,target+'.pl',source)
            perl = shutil.which('perl5.44') or shutil.which('perl')
            if not perl:
                raise FileNotFoundError('Perl 5.36 or later')
            libs = os.environ.get('AOC_DAY1_PERL_LIBS','').split(os.pathsep)
            commands.append([perl,*('-I'+p for p in libs if p),file.name,'input.txt'])
            note = 'Run the posted Perl script with the local fixture file'
        elif language=='Bash':
            if author=='UnixBashBoy':
                source=source.replace('head -c 11',"sed 's/\\*$//'")
                note='Strip the final product separator for any ID width'
            elif author=='Smylers':
                if source.strip().startswith('!'):
                    if len(snippets)!=2:
                        return None
                    source=snippets[0].replace('sort -n -r','sort -n')
                source=source.replace('cut -c 8-', "awk '{print $NF}'")
                note='Expand the posted shell-history substitution and read each count record’s last field'
            elif author!='greycat70':
                return None
            file=bench.put(w,target+'.sh',source)
            exe='bash' if author=='greycat70' else '/bin/bash'
            commands.append([exe,file.name])
        elif language=='Rust' and author=='M4N14C':
            file=bench.put(w,target+'.rs',source)
            bench.checked(bench.COMPILED['Rust']+[file.name,'-o',target],w)
            commands.append(['./'+target])
        elif language=='Rust' and author=='careyi4':
            if not bench.RUST_LIBS:
                raise FileNotFoundError('Offline anyhow rlib')
            source=re.sub(r'(?s)use utils::\{.*?\};', '', source)
            source=re.sub(r'(?m)^#\[solution.*\n', '',source)
            source=source.replace('impl Solve for D01','impl D01')
            source=source.replace('let input = file_reader::read_lines(path);',
                'let contents = std::fs::read_to_string(path)?; let input = contents.lines();')
            source += ('\nfn main() {println!("{}\\n{}",D01::part1(String::new(),"input.txt").unwrap(),'
                       'D01::part2(String::new(),"input.txt").unwrap());}\n')
            file=bench.put(w,target+'.rs',source)
            opts=['-L','dependency='+bench.RUST_LIBS,'--extern','anyhow='+bench.RUST_LIBS+'/libanyhow.rlib']
            bench.checked(bench.COMPILED['Rust']+opts+[file.name,'-o',target],w)
            commands.append(['./'+target])
        elif language=='Rust' and author=='ray10k':
            source=source.replace('use crate::varia::{Day, DayInput};','')
            head=('trait Day {fn prepare(&mut self, input:DayInput);'
                  'fn star_one(&self)->Option<&str>;fn star_two(&self)->Option<&str>;}'
                  'enum DayInput { RunOne{input_path:String},RunBoth{input_path:String},'
                  'TestOne{input_string:String} }\n')
            main=('\nfn main(){let mut d=Day01::default(); d.prepare(DayInput::RunBoth{input_path:"input.txt".to_owned()});'
                  'println!("{}\\n{}",d.star_one().unwrap(),d.star_two().unwrap());}\n')
            file=bench.put(w,target+'.rs',head+source+main)
            bench.checked(bench.COMPILED['Rust']+[file.name,'-o',target],w)
            commands.append(['./'+target])
        elif language == 'Haskell' and author == 'maitre_lld':
            package_db = os.environ.get('AOC_DAY1_GHC_PACKAGE_DB')
            if not package_db:
                raise FileNotFoundError('Set AOC_DAY1_GHC_PACKAGE_DB to the offline unordered-containers installation')
            file = bench.put(w,'Main.hs',source)
            bench.checked(bench.ghc_flags()+['-package-db',package_db,'-package','unordered-containers',
                                           file.name,'-o',target],w,timeout=55)
            commands.append(['./'+target])
            note = 'Build the posted Haskell main with its HashMap package'
        elif language=='Haskell' and author=='Foldzilla':
            file=bench.put(w,'Day1/Day1.hs',source)
            bench.put(w,'Part.hs','module Part where\ndata Part = Part1 | Part2\n')
            bench.put(w,'Parser.hs',
                'module Parser where\nimport Prelude hiding (lines)\nimport qualified Prelude as P\n'
                'integer :: String -> Integer\ninteger = read\nlines f = map f . P.lines\n'
                'parseFile f name = fmap (\\s -> (f s,())) (readFile name)\n')
            bench.put(w,'Main.hs','import Day1.Day1\nimport Part\nmain = solve1 Part1 >> solve1 Part2\n')
            bench.checked(bench.ghc_flags()+['Main.hs','-o',target],w,timeout=55)
            commands.append(['./'+target])
        elif language=='Scala':
            scala=shutil.which('scalac')
            if not scala:
                raise FileNotFoundError('Scala compiler')
            repo=Path(scala).resolve().parent.parent/'maven2'
            jars=sorted(repo.rglob('*.jar'))
            compiler=os.pathsep.join(map(str,jars))
            runtime=os.pathsep.join(str(f) for f in jars if
                f.name.startswith(('scala3-library_3-','scala-library-')))
            if author=='sim642':
                source=source.replace('import eu.sim642.adventofcodelib.IterableImplicits.*','')
                source=source.replace('.groupCount(identity)', '.groupMapReduce(identity)(_ => 1)(_ + _)')
                source=source.replace('scala.io.Source.fromInputStream(getClass.getResourceAsStream("day1.txt"))',
                                      'scala.io.Source.fromFile("input.txt")')
                entry='eu.sim642.adventofcode2026.Day1'
            elif author=='TheScown':
                source=source.replace('import lib.{Files, Problem}','').replace(' extends Problem','')
                source=source.replace('override def solve','def solve')
                source=source.replace('Files.lines("2026/day1.txt")',
                    'scala.io.Source.fromFile("input.txt").getLines().toVector')
                entry='space.scown.adventofcode.advent2026.Day1'
            elif author=='lluque8':
                source=source.replace('import aoclib.Input','')
                source=source.replace('Input("day01.txt").asList','scala.io.Source.fromFile("input.txt").getLines().toList')
                source+='\n  def main(args: Array[String]): Unit =\n    println(partOne())\n    println(partTwo())\n'
                entry='Day01'
            elif author=='lonelyroom-eklaghor':
                source=source.replace('../inputs/day1.txt','input.txt')
                entry=re.search(r'\bobject\s+(\w+)',source)[1]
            else:
                return None
            classes=w/f'classes{i}'
            classes.mkdir(exist_ok=True)
            file=bench.put(w,target+'.scala',source)
            bench.checked(['java','-XX:-UsePerfData','-cp',compiler,'dotty.tools.dotc.Main',
                '-classpath',runtime,'-d',str(classes),file.name],w,timeout=55)
            commands.append(['java','-XX:-UsePerfData','-cp',str(classes)+os.pathsep+runtime,entry])
        elif language=='C++' and author=='TheGarlicBreadstick1':
            # The published program displays the chosen IDs. Output their requested product
            # after each published set has been computed.
            source=source.replace('cout << firstPlace.value << "\\n";',
                'cout << firstPlace.value << "\\n"; '
                'cout << "Product: " << 1LL*firstPlace.value*secondPlace.value*thirdPlace.value << "\\n";')
            file=bench.put(w,target+'.cpp',source)
            bench.checked(bench.COMPILED[language]+[file.name,'-o',target],w)
            commands.append(['./'+target])
        elif language=='C++' and author in {'DeadlyRedCube','Thick-Ad-9170','DelightfulCodeWeasel','daic0r'}:
            includes=('#include <algorithm>\n#include <array>\n#include <cstdint>\n#include <cstdlib>\n'
                      '#include <fstream>\n#include <functional>\n#include <iostream>\n#include <numeric>\n'
                      '#include <print>\n#include <ranges>\n#include <string>\n#include <unordered_map>\n#include <vector>\n')
            reader=('static std::vector<std::string> read_lines(const char* path) {std::ifstream in(path);'
                    'std::vector<std::string> lines; for(std::string s;std::getline(in,s);) lines.push_back(s);return lines;}\n')
            if author=='daic0r':
                source=source.replace('#include <utils.hpp>','').replace('aoc::read_file_by_lines','read_lines')
                source=includes+reader+source
            elif author=='DeadlyRedCube':
                source=re.sub(r'(?m)^(?:export module D01;|import Util;)\s*','',source)
                source=source.replace('export namespace','namespace').replace('UnboundedArray<','std::vector<')
                source=source.replace('ary.Append','ary.push_back')
                glue=('using u32=uint32_t; using u64=uint64_t; '
                      'static u32 AsU32(const std::string& s){return (u32)std::stoul(s);}\n')
                source=includes+reader+glue+source.replace('ReadFileLines','read_lines')
                source+='\nint main(){D01::Run("input.txt");}\n'
            elif author=='Thick-Ad-9170':
                source=re.sub(r'(?m)^#include <aoc2026/[^>]+>\s*','',source)
                source=source.replace('#pragma once','')
                source=source.replace('return lines(input) | to_integer<Result> | std::ranges::to<std::vector>();',
                    'std::vector<Result> data;\n'
                    'for(auto line: input | std::views::split(\'\\n\')) if(!line.empty()) '
                    'data.push_back(std::stoll(std::string(line.begin(),line.end())));\nreturn data;')
                glue=('namespace aoc2026 { using Result=long long; using usize=std::size_t; '
                      'using isize=std::ptrdiff_t; template<class Range> constexpr Result product(Range&& r) {'
                      'Result n=1;for(auto v:r)n*=v;return n;} }\n')
                source=includes+glue+source
                source+= ('\nint main(){std::ifstream in("input.txt");std::string s((std::istreambuf_iterator<char>(in)),{});'
                          'std::cout<<aoc2026::day01::part1(s)<<"\\n"<<aoc2026::day01::part2(s)<<"\\n";}\n')
            else:
                source=source.replace('#include "stdafx.h"','')
                glue=('namespace PuzzleInput { std::ifstream file; std::string line;'
                      ' bool NextLine(){return (bool)std::getline(file,line);} } '
                      ' namespace Parse { int32_t GetInt32(){return std::stoi(PuzzleInput::line);} } '
                      ' namespace PuzzleOutput { void Submit(int,int,int part,int value){'
                      ' std::cout<<"Part "<<part<<": "<<value<<"\\n";} }\n')
                source=includes+glue+source
                source+= ('\nint main(){ PuzzleInput::file.open("input.txt");Puzzle01_A_2026();'
                          ' PuzzleInput::file.close();PuzzleInput::file.clear();'
                          ' PuzzleInput::file.open("input.txt");Puzzle01_B_2026(); }\n')
            file=bench.put(w,target+'.cpp',source)
            compiler=['g++-16','-std=c++23','-O3','-mcpu=apple-m1'] if author=='Thick-Ad-9170' else bench.COMPILED['C++']
            bench.checked(compiler+[file.name,'-o',target],w,timeout=55)
            commands.append(['./'+target])
        elif language=='Pascal':
            exe=shutil.which('fpc')
            if not exe:
                raise FileNotFoundError('Free Pascal')
            units=next(Path(exe).resolve().parent.parent.rglob('system.ppu'),None)
            flags=['-O3']
            if units:
                flags+=['-n','-Fu'+str(units.parent.parent/'*')]
                sdk=os.environ.get('SDKROOT')
                if sdk:
                    flags+=['-XR'+sdk,'-Fl'+sdk+'/usr/lib']
            if author=='bigtlb':
                bench.put(w,'Day01.pas',source)
                source=('program LocalDriver; {$mode objfpc}{$H+}\nuses Classes,Day01;var lines:TStringList;'
                        'begin lines:=TStringList.Create; lines.LoadFromFile(ParamStr(1));'
                        'WriteLn(SolvePart1(lines));WriteLn(SolvePart2(lines));lines.Free;end.\n')
            file=bench.put(w,target+'.pas',source)
            bench.checked([exe,*flags,'-o'+target,file.name],w,timeout=55)
            args=[] if author=='siddfinch' else ['input.txt']
            commands.append(['./'+target,*args])
        elif language in {'D','Crystal','COBOL'}:
            ext={'D':'.d','Crystal':'.cr','COBOL':'.cob'}[language]
            if language == 'COBOL':
                # A line-sequential file reads space padding for shorter IDs.
                source = source.replace('01 INPUTRECORD PIC 9(3).', '01 INPUTRECORD PIC X(3).')
                source = source.replace('77 RESULT PIC 9(10)', '77 REC-ID PIC 9(3).\n         77 RESULT PIC 9(10)')
                source = source.replace('COMPUTE WS-ID(INPUTRECORD) = INPUTRECORD.',
                                        'COMPUTE REC-ID = FUNCTION NUMVAL(INPUTRECORD).\n'
                                        '           MOVE REC-ID TO WS-ID(REC-ID).')
                source = source.replace('WS-COUNT(INPUTRECORD)', 'WS-COUNT(REC-ID)')
            file=bench.put(w,target+ext,source)
            build={'D':['ldc2','-O3','-release','-of='+target,file.name],
                   'Crystal':['crystal','build','--release',file.name,'-o',target],
                   'COBOL':['cobc','-x','-free','-O3','-o',target,file.name]}[language]
            if language=='D' and author=='Dullstar':
                bench.put(w,'input.d','module input; import std.file: readText; string get_input(int year,int day) {return readText("input.txt");}')
                source += '\nvoid main(){ auto r=solve(parse_input()); writeln(cast(long)r.pt1);writeln(cast(long)r.pt2); }\n'
                bench.put(w,file.name,source)
                build.append('input.d')
            if language=='Crystal' and author=='greenergarlic':
                source=source.split('puts "part 1"')[0]+'\nputs part1(REAL_INPUT)\nputs part2(REAL_INPUT)\n'
                bench.put(w,file.name,source)
            if language=='COBOL':
                executable=shutil.which('cobc')
                if executable:
                    root=Path(executable).resolve().parent.parent
                    cfg=root/'share/gnucobol/config/default.conf'
                    names.add('d01b.input')
                    build[1:1]=['-conf='+str(cfg),'-A','-I'+str(root/'include'),
                                '-L'+str(root/'lib'),'-Q','-Wl,-rpath,'+str(root/'lib')]
            bench.checked(build,w,timeout=55)
            commands.append(['./'+target])
        elif language=='Emacs Lisp' or (language=='Lisp' and author=='Lispwizard'):
            if author=='Lispwizard':
                source=source.replace("(require'cl)","(require 'cl-lib) (require 'subr-x)")
                source=source.replace('(incf ','(cl-incf ').replace('(loop ','(cl-loop ').replace('(second ', '(cadr ')
                source += ('\n(let ((input (with-temp-buffer (insert-file-contents "input.txt") '
                           '(string-trim-right (buffer-string))))) '
                           '(princ (aoc2026-01-part1 input)) (terpri) '
                           '(princ (aoc2026-01-part1 input t)) (terpri))\n')
            if author=='MrJakobsen':
                if '(defun puz-parse' not in source:
                    return None
                source = "(require 'cl-lib)\\n"+source[source.index('(defun puz-parse'):]
                source = re.sub(r'(?m)^\(message .*\n','',source)
                source = source.replace("\\n","\n",1)
                source += ('\n(with-current-buffer (get-buffer-create "*puz-scratch*")'
                    ' (insert-file-contents "input.txt"))'
                    ' (princ (puz-solve-part1 (puz-parse))) (terpri)'
                    ' (princ (puz-solve-part2 (puz-parse))) (terpri)\n')
            file=bench.put(w,target+'.el',source)
            emacs=shutil.which('emacs')
            if not emacs:
                raise FileNotFoundError('Emacs')
            root=Path(emacs).resolve().parent.parent
            data=next((root/'share/emacs').glob('[0-9]*'),None)
            dump=next(root.rglob('*.pdmp'),None)
            base=['/usr/bin/env',f'EMACSDATA={data}/etc',f'EMACSLOADPATH={data}/lisp',emacs] if data else [emacs]
            if dump:
                base+=['--dump-file',str(dump)]
            commands.append(base+['--quick','--batch','-l',file.name])
        elif language=='Forth':
            exe=shutil.which('gforth')
            if not exe:
                raise FileNotFoundError('Gforth')
            root=Path(exe).resolve().parent.parent
            image=next(root.rglob('gforth.fi'),None)
            source+='\ns" input.txt" read-ascii-file bye\n'
            file=bench.put(w,target+'.fs',source)
            args=['--image-file',str(image),'-p',str(image.parent)+':'+str(root/'share/gforth/0.7.3')] if image else []
            commands.append([exe,*args,str(file)])
        elif language in {'Goal','Ivy','Rockstar','Racket','Easylang','APL','BQN'}:
            exe,ext={
                'Goal':('goal','.goal'),'Ivy':('ivy','.ivy'),'Rockstar':('rockstar','.rock'),
                'Racket':('racket','.rkt'),'Easylang':('easylang','.el'),
                'APL':('apl','.apl'),'BQN':('BQN','.bqn'),
            }[language]
            if language=='Goal':
                if author=='oantolin':
                    source='f:'+source.strip()+'\nsay f["input.txt"]\n'
                elif author=='anaseto':
                    names.add('i/01')
                elif author=='mandus':
                    source=re.sub(r'(?m)^say .*$',"say f'3 -3",source)
            if language=='Ivy':
                if 'op part1' in source:
                    source += "\\nlines = sys 'read' 'input.txt'\\npart1 lines\\npart2 lines\\n".replace('\\n','\n')
                else:
                    source = "ids = ivy@ sys 'read' 'input.txt'\n"+source
            if language=='BQN' and author=='flwyd':
                helper = (bench.BASE/'helpers'/'flwyd-strings.bqn').read_text()
                bench.put(w,'strings.bqn',helper)
                if '•Import "../../lang/bqn/runner.bqn"' in source:
                    source = source.replace('../../lang/bqn/strings.bqn','strings.bqn')
                    source = source[:source.index('⟨day, •args⟩')]
                else:
                    source = ('strings ← •Import "strings.bqn"\nday ← {\n'+source+'\n}\n')
                source += '\nlines ← •file.Lines "input.txt"\n•Out day.Part1 lines\n•Out day.Part2 lines\n'
                note = 'Use the published BQN functions and strings module with local fixture lines'
            if language=='Easylang' and author=='chkas':
                source = source.split('\ninput_data\n',1)[0]+'\n'
                note = 'Read the fixture through stdin with the published example input removed'
                runtime = os.environ.get('AOC_DAY1_EASYLANG_RUNTIME')
                if runtime:
                    file = bench.put(w,target+ext,source)
                    commands.append(['node',str(bench.BASE/'easylang-runner.mjs'),str(file),runtime])
                    continue

            if language=='Racket' and author=='RudeGuy2000':
                source='#lang racket\n'+source+'\n(for-each displayln (solve "input.txt"))\n'
            file=bench.put(w,target+ext,source)
            if language == 'APL':
                commands.append([exe,'--noSV','--script','-f',file.name])
                continue
            args=['input.txt'] if language=='Racket' and '#:args' in source else []
            commands.append([exe,file.name,*args])
        else:
            return None
    if not commands:
        return None
    if any(not cmd[0].startswith('.') and shutil.which(cmd[0]) is None for cmd in commands):
        missing=[cmd[0] for cmd in commands if not cmd[0].startswith('.') and shutil.which(cmd[0]) is None]
        raise FileNotFoundError(', '.join(dict.fromkeys(missing)))
    message=locals().get('note','Use the published algorithm with a local input and runnable entry point')
    return commands,message,names
