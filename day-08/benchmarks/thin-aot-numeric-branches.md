# Day 8 Part 1 thin AOT

Mech matched or beat C in 7 of 8 measured comparisons and led the
fastest public implementation tested in 8 of 8. The C
reference uses the same adaptive window and prefix algorithm with ASCII text,
compiled with Apple Clang using `-O3 -flto=thin -mcpu=apple-m1`.
[C reference](c-reference.c)

## Launch to exit (ms)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.280 | 1.283 | 1.296 | 1.542 | 1.537 | 1.543 | 1.548 | 1.350 | 2.434 | 1.389 | 0.990× | 0.951× |
| Puzzle | 1.263 | 1.264 | 1.281 | 1.526 | 1.524 | 1.509 | 1.515 | 1.323 | 2.390 | 1.365 | 0.987× | 0.956× |
| Start 1,000,000 | 1.292 | 1.294 | 1.310 | 1.755 | 1.548 | 1.554 | 1.560 | 1.357 | 2.443 | 1.396 | 0.988× | 0.954× |
| Length 4,096 | 1.457 | 1.293 | 1.303 | 1.563 | 1.622 | 1.618 | 1.632 | 1.569 | 2.482 | 1.437 | 0.992× | 0.900× |

## Preloaded raw input (µs)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.520 | 0.073 | 0.076 | 0.457 | 0.182 | 0.129 | 0.337 | 0.665 | 0.573 | 0.599 | 0.962× | 0.571× |
| Puzzle | 0.857 | 0.084 | 0.082 | 2.040 | 0.341 | 0.294 | 0.527 | 0.777 | 0.581 | 0.610 | 1.021× | 0.285× |
| Start 1,000,000 | 1.223 | 0.098 | 0.104 | 106.529 | 0.552 | 0.504 | 0.778 | 0.834 | 0.641 | 0.669 | 0.943× | 0.194× |
| Length 4,096 | 153.512 | 0.559 | 0.633 | 3.873 | 64.931 | 65.972 | 76.083 | 207.540 | 21.297 | 21.113 | 0.883× | 0.144× |

Each launch median uses 101 shuffled runs after ten warmups on the Apple M1
Mac mini. Each preloaded median uses 31 measured batches in each of three
fresh processes. Both windows include parsing the same raw input, solving, and
producing the verified newline-terminated answer. Launch also includes real
stdin, stdout, and the process lifetime. The preloaded host links the exact
Cranelift object from the standalone build. The start-at-1,000,000 case uses
2,048 solves per batch to reduce timer rounding. [Raw samples](thin-aot-numeric-branches.json)

## Independent C comparison

The preloaded puzzle ran in 83.74 ns for Mech and 82.03 ns for C in
both rounds, or 1.021× C. The other seven ratios were below 1× in both rounds.

The repeat run used the same executables, with 301 measured launches after
ten warmups and nine fresh processes for preloaded input. Each preloaded
process recorded 31 measured batches. Both windows verified the answer from
the same raw input. [Raw samples](thin-aot-numeric-branches.json)

| Input | Launch Mech / C | Preloaded Mech / C |
|---|---:|---:|
| Example | 0.995× | 0.965× |
| Puzzle | 0.993× | 1.021× |
| Start 1,000,000 | 0.994× | 0.939× |
| Length 4,096 | 0.990× | 0.883× |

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

The measured source handles the optional `number/parse-u64` result explicitly. Thin AOT retains cached decimal fields and lowers a comparison of a proven canonical Boolean with a Boolean literal to a direct branch.

[Measured Mech source](https://github.com/mech-lang/advent-of-code/blob/b6599a6ade2663626700001783ce4780bcded0d5/day-08/password.mec)
