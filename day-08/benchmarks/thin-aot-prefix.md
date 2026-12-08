# Day 8 Part 1 thin AOT

Mech matched or beat C in 7 of 8 measured comparisons and led the
fastest public implementation tested in 8 of 8. The C
reference uses the same adaptive window and prefix algorithm with ASCII text,
compiled with Apple Clang using `-O3 -flto=thin -mcpu=apple-m1`.
[C reference](c-reference.c)

## Launch to exit (ms)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.183 | 1.190 | 1.192 | 1.433 | 1.425 | 1.434 | 1.434 | 1.237 | 2.166 | 1.274 | 0.999× | 0.962× |
| Puzzle | 1.176 | 1.183 | 1.195 | 1.431 | 1.427 | 1.424 | 1.426 | 1.235 | 2.151 | 1.272 | 0.990× | 0.958× |
| Start 1,000,000 | 1.178 | 1.189 | 1.195 | 1.625 | 1.426 | 1.429 | 1.425 | 1.238 | 2.181 | 1.277 | 0.995× | 0.960× |
| Length 4,096 | 1.347 | 1.190 | 1.195 | 1.445 | 1.489 | 1.500 | 1.507 | 1.446 | 2.204 | 1.322 | 0.996× | 0.900× |

## Preloaded raw input (µs)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.503 | 0.070 | 0.074 | 0.443 | 0.176 | 0.125 | 0.326 | 0.643 | 0.553 | 0.579 | 0.954× | 0.565× |
| Puzzle | 0.829 | 0.082 | 0.079 | 1.972 | 0.330 | 0.284 | 0.510 | 0.753 | 0.561 | 0.589 | 1.034× | 0.289× |
| Start 1,000,000 | 1.183 | 0.096 | 0.100 | 104.297 | 0.534 | 0.488 | 0.752 | 0.810 | 0.621 | 0.647 | 0.961× | 0.197× |
| Length 4,096 | 148.488 | 0.527 | 0.613 | 3.744 | 62.821 | 63.749 | 73.639 | 200.712 | 20.577 | 20.376 | 0.860× | 0.141× |

Each launch median uses 101 shuffled runs after ten warmups on the Apple M1
Mac mini. Each preloaded median uses 31 measured batches in each of three
fresh processes. Both windows include parsing the same raw input, solving, and
producing the verified newline-terminated answer. Launch also includes real
stdin, stdout, and the process lifetime. The preloaded host links the exact
Cranelift object from the standalone build. The start-at-1,000,000 case uses
2,048 solves per batch to reduce timer rounding. [Raw samples](thin-aot-prefix.json)

## Independent C comparison

The repeat run used the same executables, with 301 measured launches after
ten warmups and nine fresh processes for preloaded input. Each preloaded
process recorded 31 measured batches. Both windows verified the answer from
the same raw input. [Raw samples](thin-aot-prefix.json)

| Input | Launch Mech / C | Preloaded Mech / C |
|---|---:|---:|
| Example | 0.995× | 0.926× |
| Puzzle | 0.996× | 1.028× |
| Start 1,000,000 | 0.997× | 0.961× |
| Length 4,096 | 0.995× | 0.865× |

The Rust entries include Fadi88’s expansion and indexing variants, ephemient’s
indexing implementation, and SkiFire13’s implementation. The new Rust builds
use Rust 1.98, native CPU targeting, and fat LTO.
[Fadi88 Rust](https://github.com/Fadi88/AoC/blob/master/2026/days/day08/src/lib.rs) ·
[ephemient Rust](https://github.com/ephemient/aoc2026/blob/94f864acfe3b0b3e25fb848684993f7cb855b6f9/rs/src/day8.rs) ·
[SkiFire13 Rust](https://github.com/SkiFire13/adventofcode-2026-rs/blob/048719204faa9531f2e36876d0cd049225b55aad/src/day8.rs)

The C++23 harness runs the solver from DeadlyRedCube’s 0.46 ms submission,
keeps its token and number parsing helpers, and adapts line reads and answer
formatting to stdin and stdout. It uses the same Clang optimization, LTO, and
CPU flags as the C reference.
[DeadlyRedCube C++](https://github.com/DeadlyRedCube/AdventOfCode/blob/697075a32703c7cccecf1348832d20378c07e288/2026/D08.ixx)

Both Nim builds use the same p88h solver. The lean host keeps the original
parser and omits the unused networking prelude. It links only libSystem.
[p88h Nim](https://github.com/p88h/aoc2026/blob/c394a19304941f633b8d171ed247b49a35106f9d/src/day08.nim) ·
[Original profile](README.md)

The Mech source traces contiguous windows backward through copying steps and
builds a shared prefix when it is cheap to do so. Thin AOT caches the requested
input fields and parses eligible decimal fields during that pass. For a
proved reverse-append loop with enough buffer space, Cranelift keeps the
buffer address and capacity checks outside the repeated copy. A program that
publishes one line can return its text descriptor directly on success, and
short ASCII reversals used only by stdout can use caller-owned storage.
The lexical integrity check still rejects an invalid password request.
In the emitted code, its successful edge establishes that `fits` is true,
so the following choice tests only whether the requested length is positive.
The same proof can use checked unsigned bounds to omit a redundant
arithmetic guard. Document constraints retain their publication checks.

Thin AOT also omits six unused line-bound loads when every read of those lines uses the cached suffix. Whole-line and other word readers still receive the full span.

[Shared Mech source](https://github.com/mech-lang/advent-of-code/blob/0a504f7e4f2915c92ec23c56ae74f6777d67fbf8/day-08/password.mec)
