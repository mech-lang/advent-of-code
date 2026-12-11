# Day 7 Part 1 thin AOT

[Measured Mech sources](https://github.com/mech-lang/advent-of-code/tree/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07) precede the change to optional number parsing. The timing samples below belong to those sources.

Both Mech variants were faster than Fadi88’s Rust solver in every measured case.
The closest result was the indexed solver on the deep chain with preloaded
input at 0.979× Rust. The run used an Apple M1 Mac mini with macOS 15.6.1.
The run reused the inputs, reference binaries and timing procedure.
[Original comparison](README.md) · [Raw samples and build hashes](thin-aot-optimized.json)

Both Mech sources scan manuals of up to 16 rules in input order and evaluate
each rule when its dependencies are ready. For larger inputs, the indexed
solver builds a rule map and the compact solver looks up rules directly in
the input. Their depth-first traversal carries resolved points back to their
parents. Cranelift compiles the traversal and arithmetic. The thin host
handles hash tables, UTF-8 spans and I/O.
[Indexed Mech](https://github.com/mech-lang/advent-of-code/blob/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07/part1.mec) · [Compact Mech](https://github.com/mech-lang/advent-of-code/blob/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07/compact.mec)

The compiler reuses private map storage after the preceding version’s last read
and uses hash lookups as maps grow. It indexes repeated line-prefix searches
over immutable text and reads projected words from borrowed spans.
Rust and Nim retain exact rational coordinates. Mech uses `f64`.
Every timed input produced the same formatted answer in all four solvers.
A separate CRLF case verified fractional results numerically.
[Fadi88’s Rust source](https://github.com/Fadi88/AoC/blob/161ebd4b228e65a2ecf23853c23241d198816e45/2026/days/day07/src/lib.rs) · [p88h’s Nim source](https://github.com/p88h/aoc2026/blob/40677c27ba52bf84e094e778d3d7cccf365acfbb/src/day07.nim)

Launch-to-exit starts with the prebuilt executable and includes reading stdin,
parsing, solving, formatting and exiting. The medians use 51 shuffled launches
with five warmups. The preloaded window starts with raw UTF-8 in memory and
includes rule parsing, working storage, solving and formatting. Its medians use
31 batches in each of three fresh processes with five warmup batches per process.
The preloaded Mech host links the same Cranelift object as the standalone executable.

## Launch-to-exit (ms)

| Input | Rules reachable | Rust | Nim | Mech indexed · × Rust | Mech compact · × Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Example | 7 | 2.221 | 3.022 | 1.951 · 0.879× | 1.951 · 0.879× |
| 100 | 20 | 2.251 | 3.077 | 1.985 · 0.882× | 1.981 · 0.880× |
| 1,000 | 140 | 2.467 | 3.623 | 2.141 · 0.868× | 2.086 · 0.845× |
| 4,000 | 140 | 3.071 | 4.848 | 2.519 · 0.820× | 2.280 · 0.742× |
| 1,500 deep | 1,500 | 2.795 | 5.421 | 2.558 · 0.915× | 2.528 · 0.905× |

## Preloaded raw text (µs)

| Input | Rules reachable | Rust | Nim | Mech indexed · × Rust | Mech compact · × Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Example | 7 | 1.743 | 4.933 | 1.547 · 0.887× | 1.543 · 0.885× |
| 100 | 20 | 17.41 | 42.89 | 12.53 · 0.720× | 9.22 · 0.530× |
| 1,000 | 140 | 172.21 | 411.50 | 101.00 · 0.587× | 57.00 · 0.331× |
| 4,000 | 140 | 638.54 | 1,359.38 | 287.00 · 0.449× | 100.00 · 0.157× |
| 1,500 deep | 1,500 | 412.79 | 1,617.33 | 404.00 · 0.979× | 403.00 · 0.976× |
