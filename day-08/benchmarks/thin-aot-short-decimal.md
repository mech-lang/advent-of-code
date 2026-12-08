# Day 8 Part 1 thin AOT

Mech matched or beat C in 6 of 8 measured comparisons and led the
fastest public implementation tested in 8 of 8. The C
reference uses the same adaptive window and prefix algorithm with ASCII text,
compiled with Apple Clang using `-O3 -flto=thin -mcpu=apple-m1`.
[C reference](c-reference.c)

## Launch to exit (ms)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.233 | 1.244 | 1.244 | 1.491 | 1.496 | 1.489 | 1.492 | 1.295 | 2.308 | 1.332 | 1.000× | 0.961× |
| Puzzle | 1.227 | 1.234 | 1.237 | 1.492 | 1.493 | 1.482 | 1.486 | 1.290 | 2.298 | 1.327 | 0.997× | 0.957× |
| Start 1,000,000 | 1.235 | 1.241 | 1.246 | 1.694 | 1.497 | 1.497 | 1.503 | 1.301 | 2.307 | 1.330 | 0.997× | 0.954× |
| Length 4,096 | 1.437 | 1.277 | 1.276 | 1.537 | 1.606 | 1.594 | 1.603 | 1.550 | 2.431 | 1.421 | 1.001× | 0.898× |

## Preloaded raw input (µs)

| Input | Mech before | Mech thin AOT | C | Fadi88 Rust expansion | Fadi88 Rust indexed | ephemient Rust | SkiFire13 Rust | DeadlyRedCube C++ | p88h Nim | p88h Nim lean host | Mech / C | Mech / fastest public |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.521 | 0.072 | 0.076 | 0.457 | 0.182 | 0.129 | 0.337 | 0.677 | 0.572 | 0.599 | 0.946× | 0.559× |
| Puzzle | 0.857 | 0.082 | 0.082 | 2.032 | 0.341 | 0.294 | 0.527 | 0.776 | 0.580 | 0.613 | 1.000× | 0.279× |
| Start 1,000,000 | 1.224 | 0.098 | 0.104 | 108.468 | 0.552 | 0.505 | 0.790 | 0.844 | 0.641 | 0.670 | 0.948× | 0.194× |
| Length 4,096 | 160.613 | 0.578 | 0.668 | 4.036 | 67.618 | 68.707 | 78.231 | 213.589 | 22.335 | 22.255 | 0.865× | 0.143× |

Each launch median uses 101 shuffled runs after ten warmups on the Apple M1
Mac mini. Each preloaded median uses 31 measured batches in each of three
fresh processes. Both windows include parsing the same raw input, solving, and
producing the verified newline-terminated answer. Launch also includes real
stdin, stdout, and the process lifetime. The preloaded host links the exact
Cranelift object from the standalone build. The start-at-1,000,000 case uses
2,048 solves per batch to reduce timer rounding. [Raw samples](thin-aot-short-decimal.json)

## Independent C comparison

The preloaded puzzle measured 1.000000×
C in the full comparison and 0.994302× in the repeat.
The launch medians for the example and 4,096-letter case were
1.000066× and
1.000523× C in the full comparison.
In the repeat, the example was 0.996994× and
the 4,096-letter case was 1.001044× C.

The repeat run used the same executables, with 301 measured launches after
ten warmups and nine fresh processes for preloaded input. Each preloaded
process recorded 31 measured batches. Both windows verified the answer from
the same raw input. [Raw samples](thin-aot-short-decimal.json)

| Input | Launch Mech / C | Preloaded Mech / C |
|---|---:|---:|
| Example | 0.997× | 0.942× |
| Puzzle | 0.995× | 0.994× |
| Start 1,000,000 | 0.996× | 0.931× |
| Length 4,096 | 1.001× | 0.854× |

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

The measured source handles the optional `number/parse-u64` result explicitly. Thin AOT lowers comparisons of proven Boolean values against Boolean literals to direct branches. Its shared ASCII suffix parser uses fixed place values for the first four digits and continues with the general checked parse for longer numbers.

[Measured Mech source](https://github.com/mech-lang/advent-of-code/blob/b6599a6ade2663626700001783ce4780bcded0d5/day-08/password.mec)
