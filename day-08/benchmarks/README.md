# Day 8 Part 1 benchmark

The latest run compares the shared-prefix solver with C, C++, Rust, and Nim.
[Latest thin AOT timings](thin-aot-prefix.md) · [Integrity assertion timings](assertion-bounds.md) ·
[Hosted branch optimization and Day 2 comparison](compact-branches.md) ·
[Shared AOT and JIT optimization for the compact solver](compact-aot-informed.md) ·
[Compact solver bytecode dispatch](compact-dispatch.md) ·
[Compact solver shared AOT optimization](compact-execution.md) ·
[Compact solver interpreter and JIT timings](compact-hosted.md) ·
[Managed transaction timings](managed-commit.md) ·
[Prebuilt program timings](prebuilt-artifact.md) ·
[Overload resolution timings](overload-resolution.md) ·
[Source indexing timings](resolver-admission.md) · [Shared AOT and JIT lowering](aot-jit-lowering.md) ·
[Previous hosted timings](clean-source-startup.md)

The tables below cover the earlier indexed solver.

The paired rerun measures the compiler's indexed string join lowering. [Optimized thin AOT](thin-aot-optimized.md)

The M1 Mac mini ran all solutions on the same inputs and checked the full output
against an integer reference. Thin AOT Mech was fastest to exit on the puzzle
and the short synthetic windows. Indexed Rust led on preloaded short windows.
Rust's Part 1 expansion led on the 4,096-letter window.

The Rust expansion uses Fadi88's posted Part 1. The indexed Rust row calls the
same author's Part 2 index recurrence with the Part 1 start and length. Nim uses
p88h's Part 1, which traces the whole window backward while it fits in one copy
block, then builds just enough of the prefix to read it. Each reference has a
stdin/stdout wrapper for one part.
[Reddit megathread](https://www.reddit.com/r/adventofcode/comments/1yfoqla/2026_day_8_solutions/) ·
[Fadi88 source](https://github.com/Fadi88/AoC/blob/master/2026/days/day08/src/lib.rs) ·
[p88h source](https://github.com/p88h/aoc2026/blob/main/src/day08.nim) ·
[Mech source](https://github.com/mech-lang/advent-of-code/blob/c3da63d/day-08/password.mec) · [Raw samples](part1.json)

## Launch-to-exit (ms)

Each median uses 101 launches with 10 warmups and shuffled program order. A
prefilled pipe supplies the identical input to each process. Timings include
startup, stdin reads, puzzle parsing, solving, stdout, and exit. Builds are
Cranelift thin AOT, Rust 1.98 with optimized native code and fat LTO, and
Nim 2.4.2 with Apple Clang 17, LTO, and the author's danger mode.

| Input | Original Mech | Short Mech | Rust expansion | Rust indexed | Nim | Short Mech / fastest reference |
|---|---:|---:|---:|---:|---:|---:|---:|
| Example | 1.169 | 1.173 | 1.445 | 1.447 | 2.092 | 0.81× |
| Puzzle | 1.171 | 1.178 | 1.445 | 1.443 | 2.084 | 0.82× |
| Start 1,000,000 | 1.181 | 1.190 | 1.646 | 1.454 | 2.121 | 0.82× |
| Length 4,096 | 1.534 | 1.549 | 1.459 | 1.522 | 2.147 | 1.06× |

## Preloaded UTF-8 text (µs)

These medians use 31 measured batches in each of three fresh processes.
Each process warms up for five batches. The timed loop starts with the full
input text in memory and includes puzzle parsing, solving, and producing a
formatted result. Mech links the same Cranelift object as the standalone
binary. The benchmark host borrows the input and captures the output in memory.

| Input | Original Mech | Short Mech | Rust expansion | Rust indexed | Nim | Short Mech / fastest reference |
|---|---:|---:|---:|---:|---:|---:|---:|
| Example | 0.800 | 0.812 | 0.443 | 0.176 | 0.554 | 4.62× |
| Puzzle | 1.581 | 1.609 | 1.966 | 0.330 | 0.561 | 4.87× |
| Start 1,000,000 | 2.031 | 2.062 | 105.938 | 0.555 | 0.648 | 3.71× |
| Length 4,096 | 346.637 | 354.348 | 3.720 | 62.804 | 20.562 | 95.27× |

## CPU samples and source changes

String slicing, span lookup, indexing, and join helpers accounted for
292 of 560 samples on the puzzle
and 289 of 573 on the long window.
The compiled entry accounted for 254 samples on
the long window. These are program-counter samples from a separate run.
Mech traces each output character back to the seed individually. Rust's Part 1
copies the prefix once and reads the entire contiguous window.

The shared solver went from 29 to 22 code lines, or
43 to 36 including
the literate header and comments. The shorter version uses the existing strict
decimal parser and an overflow-safe triangular boundary. Both the interpreter
and thin AOT passed the Part 1 and Part 2 checks.

A compact Part 1 prefix builder also returned the correct answers in the
interpreter. Thin AOT rejected its reverse slice with an explicit stride
(`RangeIncrementInclusive`). The shared solver uses the indexed approach.
