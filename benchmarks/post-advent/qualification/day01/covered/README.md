# Day 1 · checking the cost of bounds checks

15 December 2026 · Apple M1 · macOS 26B131 · Cranelift thin AOT · restricted compiler profile

**C had the lower resident median on the puzzle input. Launch was inconclusive.** The general count optimization reduced time in one loop. The paired run did not establish a full-program gain over the previous Mech build.

| Participant | Launch through exit | Resident |
| --- | ---: | ---: |
| ednl · C | 2.210229 ms | 24.666 µs |
| p88h · Nim | 2.331604 ms | 64.625 µs |
| Mech [v05](https://github.com/mech-lang/mech/commit/60f026a710694cd8f46cc41d7a22b4035fc4c2d4) | 2.220896 ms | 40.167 µs |
| Mech [v06](https://github.com/mech-lang/mech/commit/6075ff1f206621fb241ee71e47ca5dd649d8c123) | 2.215354 ms | 40.166 µs |

| v06 time divided by peer time | Launch | Resident |
| --- | ---: | ---: |
| C | 1.0023× | 1.6284× |
| Nim | 0.9501× | 0.6215× |
| Mech v05 | 0.9975× | 1.0000× |

These ratios divide raw medians within this run. In the [previous batch](../README.md), the same C executable recorded a resident median of 39.645 µs. Here 669 of its 1,000 trials were at or below 25 µs. Its fixed-width assumption fails the original two-digit example. It produced both correct answers on the timed input and is shown here as a direct comparison. The [12-day cohort](../../README.md) retains its prior admission rule.

## What changed

The [proof](count_domain.rs) checks whether every counted value is present among the probes. Aliases and deduplication preserve membership. Gathering a subset is safe in only one direction. When the proof succeeds, [Cranelift](dense.rs) can issue four key loads before updating the counters in order. Duplicate keys still accumulate. Storage checks, a scalar tail and a fallback remain. The [patch](compiler.patch) includes regression tests. The full [Mech program](day1.mec), input and host are unchanged. Compare the [prior object](before.asm), [new object](after.asm), [imports](after.build) and [relocations](after.reloc). The object still requests distinct values and a full ordering.

A separate [instrumented experiment](diagnostics.json) took 240 traces per version. The fifth interval covers borrowing scratch storage, initializing and updating the counts and preparing the table up to sorting. Its median went from 5.208 to 2.667 µs. These are internal readings from a diagnostic host. The ranking uses only the uninstrumented binaries in the plan.

## Verification

Run `python3 -B check_covered.py` here. It checks the [file digests](SHA256SUMS), [pinned plan](daily.json), [raw observations](raw.ndjson), [timing summary](results.txt), build metadata and saved outputs. It does not launch any submission. The 1,500 generated checks cover several programs, including projections in both directions and unrelated sequences. A separate 24 checks cover two stored fixtures per day. The extra 160 cases record input and output hashes without a per-row executable hash. The timing records carry the stronger identity binding described in the [study protocol](../../README.md).

The [collector](daily_collect.py) used six warmups and 1,000 measured rounds per participant and window, for 8,048 records. It randomized the order and reversed it in the next round. Launch starts before process creation and ends after exit. Resident starts after one readiness byte, immediately before sending the remaining input, and ends when the observer receives the final stdout bytes. Both include scheduling, I/O and answer production. Exact output validation follows exit. The [paired intervals](results.txt) use 500 mirrored blocks and a two-sided sign interval adjusted for all six comparisons. They target the median of the within-block ratios. Their endpoints can differ from a ratio of medians. All measurements use a development input.
