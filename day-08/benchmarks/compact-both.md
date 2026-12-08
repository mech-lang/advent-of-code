# Day 8 compact solver benchmarks

The compact Mech solution uses one recursive index lookup for each output
letter. The optimized Mech solution follows contiguous windows backward and
expands a shared prefix when useful. Each program in this comparison reads
the same raw input and emits both passwords on separate lines.
[Compact source](https://github.com/mech-lang/advent-of-code/blob/2f364e7b9e0ef59ab212c4f0b1cb99e0fed74e0f/day-08/compact.mec) · [Optimized source](https://github.com/mech-lang/advent-of-code/blob/2f364e7b9e0ef59ab212c4f0b1cb99e0fed74e0f/day-08/both.mec)

## Launch to exit (ms)

| Input | Compact Mech before proof | Compact Mech | Optimized Mech | Adaptive C | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | seligman Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.283 | 1.289 | 1.296 | 1.306 | 1.557 | 1.557 | 1.374 | 1.394 | 21.101 |
| Puzzle | 1.277 | 1.283 | 1.281 | 1.294 | 1.528 | 1.554 | 1.339 | 1.392 | 20.812 |
| Start 1,000,000 | 1.305 | 1.304 | 1.290 | 1.326 | 1.557 | 1.559 | 1.352 | 1.399 | 20.923 |
| Length 4,096 | 1.593 | 1.590 | 1.367 | 1.356 | 1.769 | 1.808 | 1.655 | 2198.598 | 27.480 |

## Preloaded raw input (µs)

| Input | Compact Mech before proof | Compact Mech | Optimized Mech | Adaptive C | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | seligman Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.009 | 1.052 | 0.477 | 0.360 | 0.723 | 1.167 | 0.998 | 1.711 | 16.760 |
| Puzzle | 1.655 | 1.665 | 0.305 | 0.229 | 1.292 | 1.775 | 1.264 | 1.598 | 32.264 |
| Start 1,000,000 | 1.943 | 1.919 | 0.283 | 0.262 | 1.522 | 2.121 | 1.377 | 1.790 | 35.523 |
| Length 4,096 | 351.000 | 352.250 | 110.125 | 112.750 | 287.839 | 318.661 | 359.724 | 2124553.375 | 7494.974 |

The M1 Mac mini used 101 shuffled launch measurements after ten warmups.
Preloaded medians use 31 batches in each of three fresh processes. Each batch
uses 1,024 solves for the shorter outputs and eight for the 4,096-letter
output. The preloaded window includes input parsing, solving, and formatting.
Each Mech memory host links the object from its standalone build. Every
launch and every benchmark process checks both passwords against an integer
reference. The 4,096-letter Nim case expands a 26.5-million-character prefix
for Part 2 and uses five launch measurements and seven one-solve preloaded
batches. [Raw samples](compact-both.json)

The C reference uses the adaptive window solver with a shared parse and two
output spans. The C++ and Nim runners call the posted solvers for each part
after a shared parse. The Rust and Python runners call the authors' respective
Part 1 and Part 2 entry points. Apple Clang builds C and C++ with
`-O3 -flto=thin -mcpu=apple-m1`. Rust 1.98 uses native CPU targeting and fat
LTO. Nim 2.4.2 uses Apple Clang and danger mode. Python uses CPython 3.14.
[C algorithm](c-reference.c) · [ephemient Rust](https://github.com/ephemient/aoc2026/blob/94f864acfe3b0b3e25fb848684993f7cb855b6f9/rs/src/day8.rs) · [SkiFire13 Rust](https://github.com/SkiFire13/adventofcode-2026-rs/blob/048719204faa9531f2e36876d0cd049225b55aad/src/day8.rs) · [DeadlyRedCube C++](https://github.com/DeadlyRedCube/AdventOfCode/blob/697075a32703c7cccecf1348832d20378c07e288/2026/D08.ixx) · [p88h Nim](https://github.com/p88h/aoc2026/blob/c394a19304941f633b8d171ed247b49a35106f9d/src/day08.nim) · [seligman Python](https://github.com/seligman/aoc/blob/master/2026/Helpers/day_08.py) · [Day 8 megathread](https://www.reddit.com/r/adventofcode/comments/1yfoqla/2026_day_8_solutions/)

## Integrity proof

Thin AOT extracts the three-field extent from the true conjunction in
`valid!`. When the materialized row has that extent, the native entry
borrows the offsets once for all three field reads. Other extents take the
checked path. The complete integrity predicate is evaluated at publication.
The Arm64 program uses one endpoint lookup for the usual input.
The same compact source measured
1.655 µs before this change and
1.665 µs after it on the puzzle input.
