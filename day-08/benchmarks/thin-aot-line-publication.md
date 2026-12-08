# Day 8 Part 1 thin AOT

The confirmation runs placed Mech at or below C in all eight comparisons.
It also beat the fastest public implementation tested in every comparison.
The C reference uses the same adaptive window and prefix algorithm with ASCII
text, compiled with Apple Clang using `-O3 -flto=thin -mcpu=apple-m1`.
[C reference](c-reference.c)

## Launch to exit (ms)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.277 | 1.291 | 1.290 | 1.554 | 1.543 | 1.554 | 1.543 | 1.345 | 2.438 | 1.385 | 1.001× | 0.960× |
| Puzzle | 1.289 | 1.296 | 1.296 | 1.554 | 1.550 | 1.547 | 1.549 | 1.344 | 2.443 | 1.396 | 1.000× | 0.964× |
| Start 1,000,000 | 1.275 | 1.285 | 1.299 | 1.743 | 1.530 | 1.533 | 1.537 | 1.345 | 2.428 | 1.381 | 0.990× | 0.956× |
| Length 4,096 | 1.454 | 1.293 | 1.300 | 1.556 | 1.619 | 1.620 | 1.617 | 1.558 | 2.485 | 1.439 | 0.995× | 0.898× |

## Preloaded raw input (µs)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.520 | 0.072 | 0.076 | 0.457 | 0.182 | 0.129 | 0.337 | 0.668 | 0.572 | 0.599 | 0.942× | 0.557× |
| Puzzle | 0.858 | 0.082 | 0.082 | 2.046 | 0.341 | 0.294 | 0.527 | 0.777 | 0.581 | 0.611 | 1.000× | 0.279× |
| Start 1,000,000 | 1.224 | 0.096 | 0.104 | 106.750 | 0.552 | 0.504 | 0.778 | 0.833 | 0.642 | 0.668 | 0.920× | 0.190× |
| Length 4,096 | 153.535 | 0.555 | 0.633 | 3.841 | 64.872 | 65.998 | 76.110 | 207.465 | 21.331 | 21.135 | 0.877× | 0.144× |

Each launch median uses 101 shuffled runs after ten warmups on the Apple M1
Mac mini. Each preloaded median uses 31 measured batches in each of three
fresh processes. Both windows include parsing the same raw input, solving, and
producing the verified newline-terminated answer. Launch also includes real
stdin, stdout, and the process lifetime. The preloaded host links the exact
Cranelift object from the standalone build. The start-at-1,000,000 case uses
2,048 solves per batch to reduce timer rounding. [Raw samples](thin-aot-line-publication.json)

## Independent C comparison

The repeat run used the same executables, with 301 measured launches after
ten warmups and nine fresh processes for preloaded input. Each preloaded
process recorded 31 measured batches. Both windows verified the answer from
the same raw input. [Raw samples](thin-aot-line-publication.json)

| Input | Launch Mech / C | Preloaded Mech / C |
|---|---:|---:|
| Example | 0.996× | 0.946× |
| Puzzle | 0.996× | 1.000× |
| Start 1,000,000 | 0.997× | 0.920× |
| Length 4,096 | 0.995× | 0.877× |

## Expanded launch comparison

The 101-run public comparison put the example launch at 1.001034× C.
The independent 301-launch repeat and the expanded 901-launch run both put
each launch case below parity. The expanded run used balanced randomized
order and checked the output of both executables for every sample.

| Input | 901-run launch / C | 301-run launch / C | Preloaded / C | Preloaded repeat / C |
|---|---:|---:|---:|---:|
| Example | 0.998859× | 0.995884× | 0.942308× | 0.945513× |
| Puzzle | 0.997452× | 0.996297× | 1.000000× | 1.000000× |
| Start 1,000,000 | 0.996687× | 0.997270× | 0.920188× | 0.920188× |
| Length 4,096 | 0.995500× | 0.995030× | 0.876543× | 0.876543× |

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

The measured source handles the optional `number/parse-u64` result explicitly. Thin AOT uses direct branches for proven Boolean values and fixed place values for short ASCII decimal suffixes. On macOS, thin AOT sends a long stdout line and its newline in one vectored write, with ordered retries for a partial write.

[Measured Mech source](https://github.com/mech-lang/advent-of-code/blob/b6599a6ade2663626700001783ce4780bcded0d5/day-08/password.mec)
