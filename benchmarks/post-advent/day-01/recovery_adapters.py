"""Offline launch and fixture adapters for recovered Day 1 submissions."""

from pathlib import Path
import os
import re
import shutil
import sys


def recovered_program(w, row, language, files, bench):
    """Provide a local entry point around the published source."""
    author = row['author']
    known = {
        'mendelmunkis', 'HAEC_EST_SPARTA', 'UseUnlucky3830', 'prince_jyggalag',
        'shmoodla', 'CEOnism', 'rjray', 'dantose', 'M4N14C', 'careyi4',
        'snubian', 'Jdup1n', 'Zymophilus', 'TimeCannotErase', 'muthm59',
        'UnixBashBoy', 'greycat70', 'Smylers', 'Foldzilla', 'dzecniv',
        'ywgdana', 'TheGarlicBreadstick1', 'Ok-Revenue-3059', 'ray10k', 'AYM123',
        'Competitive-Ant158', 'JoshuaBurg', 'TheScown', 'sim642', 'lluque8',
        'Lispwizard', 'Tipa16384', 'DeadlyRedCube', 'Thick-Ad-9170', 'DelightfulCodeWeasel', 'daic0r',
        'lonelyroom-eklaghor', 'Langston723', 'Busy-Contact-5133', 'Vim',
    }
    portable = {'Pascal', 'D', 'Crystal', 'Emacs Lisp', 'Goal', 'Ivy', 'Rockstar',
                'COBOL', 'Ada', 'Gleam', 'Racket', 'Easylang', 'APL', 'BQN', 'Forth'}
    if author not in known and language not in portable:
        return None

    snippets = [(bench.SOURCE/f['file']).read_text(encoding='utf-8-sig') for f in files]
    if any(bench.DANGEROUS.search(code) for code in snippets) and author != 'Jdup1n':
        return None
    names = bench.filenames(snippets) | {'input.txt'}
    if len(snippets) > 1 and language not in {'Pascal','Bash','Rockstar','Racket','Scala','COBOL'}:
        return None
    commands = []
    for i, source in enumerate(snippets, 1):
        target = f'recovered{i}'
        if language == 'C' and author in {'mendelmunkis','ywgdana'}:
            source = source.replace('day 1 part ', 'Part ')
            file = bench.put(w,target+'.c',source)
            bench.checked(bench.COMPILED[language]+[file.name,'-o',target],w)
            if author=='mendelmunkis':
                commands.extend([['./'+target,str(part),'input.txt'] for part in (1,2)])
            else:
                commands.append(['./'+target])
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
            commands.append(['perl',file.name,'input.txt'])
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
            file=bench.put(w,target+ext,source)
            build={'D':['ldc2','-O3','-release','-of='+target,file.name],
                   'Crystal':['crystal','build','--release',file.name,'-o',target],
                   'COBOL':['cobc','-x','-free','-O3','-o',target,file.name]}[language]
            if language=='D' and author=='Dullstar':
                bench.put(w,'input.d','module input; import std.file: readText; string get_input(int year,int day) {return readText("input.txt");}')
                source += '\nvoid main(){ auto r=solve(parse_input()); writeln(r.pt1);writeln(r.pt2); }\n'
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
                source=source.replace("(require'cl)","(require 'cl-lib)").replace('(incf ','(cl-incf ').replace('(loop ','(cl-loop ')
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
            commands.append([exe,*args,file.name])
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
            if language=='Racket' and author=='RudeGuy2000':
                source='#lang racket\n'+source+'\n(for-each displayln (solve "input.txt"))\n'
            file=bench.put(w,target+ext,source)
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
