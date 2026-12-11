# Day 7 Part 1 posted solutions

[Measured Mech sources](https://github.com/mech-lang/advent-of-code/tree/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07) precede the change to optional number parsing. The timing samples below belong to those sources.

The updated thin AOT results use the same inputs and baselines. [Optimized run](thin-aot-optimized.md)

Measured on an Apple M1 Mac mini running macOS 15.6.1. The posted Rust solver
led both posted entries in every case. Each executable answered Part 1 only.
All four returned `10185,13797` for the example and agreed on every timed
input. A separate CRLF case verified fractional results by numeric value.
[Reddit megathread](https://www.reddit.com/r/adventofcode/comments/1yeuk5m/2026_day_7_solutions/) · [Fadi88’s Rust source](https://github.com/Fadi88/AoC/blob/161ebd4b228e65a2ecf23853c23241d198816e45/2026/days/day07/src/lib.rs) · [p88h’s Nim source](https://github.com/p88h/aoc2026/blob/40677c27ba52bf84e094e778d3d7cccf365acfbb/src/day07.nim) · [Raw samples and hashes](posted-solutions.json)

Rust uses a cached recursive lookup. Nim plans the relevant connected
component and evaluates its sparse equations. Both retain exact rational
coordinates. Mech uses a dependency worklist and stores coordinates as
`f64`. The indexed version builds a rule map. The compact version searches
the input text for each rule it needs. [Indexed Mech](https://github.com/mech-lang/advent-of-code/blob/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07/part1.mec) · [Compact Mech](https://github.com/mech-lang/advent-of-code/blob/579c956f5e62eb630bd5e4e5a82defba38d354fc/day-07/compact.mec)

## Timing windows

Launch-to-exit includes spawning the standalone executable, stdin
delivery, input parsing, solving, stdout, and process exit. Each median
uses 51 launches with five warmups and shuffled program order.

Preloaded input starts with the original UTF-8 text in memory and ends
with one formatted answer. Rule parsing, indexing, solving, and working
storage creation are timed each time. Each median uses 31 batches in each
of three fresh processes, with five warmup batches per process. The
preloaded Mech host links the same Cranelift object as the standalone
command and captures the formatted answer in memory.

Both references use their posted solvers with a Part 1 stdin wrapper.
Nim 2.4.2 used the author's `-d:danger` mode with Apple Clang 17,
`-mcpu=apple-m1`, and LTO. Rust 1.98.0 used `opt-level=3`,
`target-cpu=native`, fat LTO, and one codegen unit. The local Mech v0.4
compiler emitted thin Cranelift release builds with the Day 7 grants and
unlimited work limits. The generated fixtures vary total and reachable
rules independently. Reachable counts include `SHOVEL`.

## Launch-to-exit (ms)

| Input | Reachable rules | Rust | Nim | Mech compact · × Rust | Mech indexed · × Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Example | 7 | 2.126 | 2.830 | 1.892 · 0.89× | 1.883 · 0.89× |
| 100 | 20 | 2.174 | 2.923 | 1.941 · 0.89× | 1.992 · 0.92× |
| 1,000 | 140 | 2.389 | 3.459 | 4.155 · 1.74× | 6.899 · 2.89× |
| 4,000 | 140 | 2.937 | 4.619 | 10.755 · 3.66× | 66.496 · 22.64× |
| 1,500 deep | 1,500 | 2.708 | 5.260 | 71.403 · 26.36× | 70.538 · 26.04× |

## Preloaded raw text (µs)

| Input | Reachable rules | Rust | Nim | Mech compact · × Rust | Mech indexed · × Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| Example | 7 | 1.69 | 4.76 | 7.15 · 4.22× | 7.58 · 4.48× |
| 100 | 20 | 16.77 | 41.40 | 39.75 · 2.37× | 84.81 · 5.06× |
| 1,000 | 140 | 166.46 | 398.79 | 1,856.00 · 11.15× | 4,928.00 · 29.61× |
| 4,000 | 140 | 616.46 | 1,314.29 | 7,237.00 · 11.74× | 63,994.00 · 103.81× |
| 1,500 deep | 1,500 | 402.92 | 1,566.29 | 65,221.00 · 161.87× | 68,380.00 · 169.71× |

The preloaded timings show the cost difference from rule handling. The
indexed program inserted an entry for every rule. Its original thin map
implementation searched linearly and copied the prior entries on
insertion. The compact program skips the upfront index and scans the
text whenever it needs another rule. Both variants do substantially more
lookup work when the dependency chain reaches most of the input.
