# Day 8 Part 1 thin AOT

Mech matched or beat C in 6 of eight measured comparisons and led the
fastest public implementation tested in 8 of eight. The C
reference uses the same adaptive window and prefix algorithm with ASCII text,
compiled with Apple Clang using `-O3 -flto=thin -mcpu=apple-m1`.
[C reference](c-reference.c)

## Launch to exit (ms)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.311 | 1.318 | 1.322 | 1.583 | 1.580 | 1.591 | 1.579 | 1.371 | 2.424 | 1.410 | 0.997× | 0.961× |
| Puzzle | 1.189 | 1.194 | 1.199 | 1.436 | 1.436 | 1.433 | 1.431 | 1.240 | 2.164 | 1.284 | 0.996× | 0.963× |
| Start 1,000,000 | 1.183 | 1.188 | 1.196 | 1.625 | 1.433 | 1.434 | 1.436 | 1.248 | 2.178 | 1.278 | 0.993× | 0.952× |
| Length 4,096 | 1.356 | 1.193 | 1.204 | 1.445 | 1.502 | 1.505 | 1.513 | 1.453 | 2.220 | 1.328 | 0.991× | 0.898× |

## Preloaded raw input (µs)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.529 | 0.081 | 0.079 | 0.471 | 0.187 | 0.133 | 0.342 | 0.686 | 0.588 | 0.619 | 1.025× | 0.608× |
| Puzzle | 0.829 | 0.085 | 0.079 | 1.965 | 0.330 | 0.284 | 0.510 | 0.760 | 0.562 | 0.590 | 1.071× | 0.298× |
| Start 1,000,000 | 1.183 | 0.099 | 0.100 | 103.069 | 0.534 | 0.487 | 0.759 | 0.804 | 0.620 | 0.647 | 0.990× | 0.203× |
| Length 4,096 | 148.488 | 0.531 | 0.609 | 3.733 | 62.782 | 63.738 | 73.607 | 200.746 | 20.582 | 20.411 | 0.872× | 0.142× |

Each launch median uses 101 shuffled runs after ten warmups on the Apple M1
Mac mini. Each preloaded median uses 31 measured batches in each of three
fresh processes. Both windows include parsing the same raw input, solving, and
producing the verified newline-terminated answer. Launch also includes real
stdin, stdout, and the process lifetime. The preloaded host links the exact
Cranelift object from the standalone build. The start-at-1,000,000 case uses
2,048 solves per batch to reduce timer rounding. [Raw samples](thin-aot-prefix.json)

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
parser and omits the networking prelude. Its executable links only
libSystem. The earlier build also links Apple’s Security framework.
[p88h Nim](https://github.com/p88h/aoc2026/blob/c394a19304941f633b8d171ed247b49a35106f9d/src/day08.nim) ·
[Original profile](README.md)

The Mech source traces contiguous windows backward through copying steps and
builds a shared prefix when it is cheap to do so. Thin AOT caches the requested
input fields and parses eligible decimal fields during that pass. For a
proved reverse-append loop with enough buffer space, Cranelift keeps the
buffer address and capacity checks outside the repeated copy. A program that
publishes one line can return its text descriptor directly on success, and
short ASCII reversals used only by stdout can use caller-owned storage.
The numeric suffix reader scans short ASCII decimals once. The native entry can write short reversed answers directly into its line output buffer.
The Mech timings use the v0.4 integration build with the Day 8 compiler changes.
[Shared Mech source](../password.mec)
