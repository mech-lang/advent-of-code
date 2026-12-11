"""Validate local source blobs, then build the comparison binaries in the current directory."""
from hashlib import sha1
from pathlib import Path
import json
import os
import shutil
from subprocess import run
from concurrent.futures import ThreadPoolExecutor

sources = json.loads(Path("sources.json").read_text())
for name, (expected, url) in sources.items():
    if name == "ednl.c":
        continue  # The non-finishing C submission has a separate timeout check.
    b = Path(name).read_bytes()
    def git_hash(body):
        return sha1(f"blob {len(body)}\0".encode() + body).hexdigest()
    if expected not in (git_hash(b), git_hash(b.removesuffix(b"\n"))):
        raise SystemExit(f"{name} does not match the tested blob from {url}")

read=lambda path:Path(path).read_text()
def out(path,s): Path(path).write_text(s)
def rust(name,src,body):
    out(name+'-main.rs',src+'\nfn solve(input:&str)->String {\n    '+body+'\n}\n'+read('driver.rs'))
    run(['rustc','+1.98.0','--edition=2024','-O','-Awarnings','-Ctarget-cpu=native','-Clto=thin','-Ccodegen-units=1','-Cpanic=abort','-Cstrip=symbols',name+'-main.rs','-o',name],check=True)
def ma():
    Path('util').mkdir(exist_ok=True)
    for f in ['parse.rs','integer.rs']:shutil.copy(f,'util/'+f)
    rust('ape','mod util { pub mod parse; pub mod integer; } mod ma;',r'let d=ma::parse(input); format!("{}\n{}\n",ma::part1(&d),ma::part2(&d))')
def mk():
    src=read('mk.rs').replace('use std::fs;','')
    src=src[:src.index('fn main()')]+'fn run(input:&str)->(i64,i64){\n'+src[src.index('    // parse'):]
    src=src.replace('println!("{acc}");','').replace('println!("{}", ranges.iter().map(|r| r.1 - r.0).sum::<i64>());','(acc, ranges.iter().map(|r| r.1 - r.0).sum::<i64>())')
    rust('kraemer',src,r'let (p,q)=run(input); format!("{p}\n{q}\n")')
def fadi():
    src=read('fadi.rs').split('#[cfg(test)]')[0]
    src=src[src.index('const BOUND'):].replace('Result<String>','Result<String,()>')
    rust('fadi88',src,r'format!("{}\n{}\n",part_1(input).unwrap(),part_2(input).unwrap())')
def hh():
    src=read('hh.rs').replace('use AdventOfCode2026::solve;','')
    src=src[:src.index('fn main()')]+src[src.index('fn parse('):]
    rust('magnus',src,r'let d=parse(input); format!("{}\n{}\n",part1(d.clone()),part2(d))')
def nim():
    common=read('common.full.nim')
    out('common.nim','import std/[strutils, algorithm]\nexport strutils, algorithm\n'+common[common.index('proc lines*'):common.index('proc blocks*')])
    out('nimdriver.nim',r'''import p88h, std/[os,monotimes,times,strutils]
proc solve(input:string):string {.noinline.} =
  let data=parse(input)
  result = $part1(data) & "\n" & $part2(data) & "\n"
let data = stdin.readAll()
let output = solve(data)
if paramCount() > 0:
  let n = parseInt(paramStr(1))
  discard solve(data)
  let start = getMonoTime()
  for i in 0..<n:
    let answer = solve(data)
    if answer != output: quit(2)
  stderr.writeLine((getMonoTime()-start).inNanoseconds)
stdout.write(output)
''')
    run([os.environ.get("NIM","nim"),'c','--hints:off','--cc:clang','-d:danger','--passC:-mcpu=apple-m1','--passC:-O3','--passC:-flto=thin','--passL:-flto=thin','--nimcache:'+os.getcwd()+'/nimcache','-o:nim11','nimdriver.nim'],check=True)

src=Path('cpp.ixx').read_text()
util=Path('Helpers.ixx').read_text()
interval=Path('Interval.ixx').read_text()
code=r'''#include <iostream>
#include <sstream>
#include <ranges>
#include <vector>
#include <algorithm>
#include <optional>
#include <string>
#include <chrono>
#include <cstdlib>
#include <utility>
using s64 = long long;
template<class Range> static s64 Sum(Range range) { s64 total=0; for(auto x:range) total+=x; return total; }
static std::vector<std::string> ReadFileLines(const std::string& s) {
   std::vector<std::string> lines;
   std::istringstream f(s);
   for (std::string line; std::getline(f,line);) lines.push_back(std::move(line));
   return lines;
}
'''
code+=interval[interval.index('template <typename T>'):]+'\n'
code+=util[util.index('  enum class KeepEmpty'):util.index('  template <typename... t_args>',util.index('  enum class KeepEmpty'))]
code+=util[util.index('  s64 AsS64'):util.index('  u32 AsU32',util.index('  s64 AsS64'))]
code+='std::pair<s64,s64> Run(const std::string& path)\n'+src[src.index('  {\n    enum class Cond'):src.rindex('}')]
code=code.replace(r'std::print("Part 1: {}\n", p1);','').replace(r'std::print("Part 2: {}\n", Sum(intervals | std::views::transform(&I::Length)));','return {p1, Sum(intervals | std::views::transform(&I::Length))};')
code+=r'''
static std::string solve(const std::string& input) {
    auto [a,b]=Run(input);
    return std::to_string(a)+"\n"+std::to_string(b)+"\n";
}
int main(int argc,char** argv) {
    std::ios::sync_with_stdio(false);
    std::string data(std::istreambuf_iterator<char>(std::cin),{});
    auto answer=solve(data);
    if(argc>1) {
        int n=std::atoi(argv[1]);
        if(solve(data)!=answer) return 1;
        auto t=std::chrono::steady_clock::now();
        for(int i=0;i<n;i++) {
            auto v=solve(data);
            asm volatile("" : : "r"(&v) : "memory");
        }
        auto dt=std::chrono::steady_clock::now()-t;
        std::cerr<<std::chrono::duration_cast<std::chrono::nanoseconds>(dt).count()<<"\n";
    }
    std::cout<<answer;
}
'''
Path('cube.cpp').write_text(code)
run(['clang++','-std=c++23','-O3','-mcpu=apple-m1','-flto=thin','cube.cpp','-o','cube'],check=True)
run(['clang','-std=c17','-O3','-fwrapv','-mcpu=apple-m1','-flto=thin','-Wall','-Wextra','-Werror','-o','cref','reference.c'],check=True)
with ThreadPoolExecutor(3) as pool:
    list(pool.map(lambda f:f(), [ma,nim,mk,fadi,hh]))
