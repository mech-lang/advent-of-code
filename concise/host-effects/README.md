# Day 8 on the Apple M1, December 16–17, 2026

**Launch order still determines the mixed result.** On all four inputs, the program launched first was faster. That held with neither host edit, either edit alone and both together. The [historical mixed launch score](../windows/README.md) remains **4/8** for Mech. This experiment found no statistically clear speedup from the newline change, the allocator change or their combination.

## Mech against ednl's C program

The current Mech build includes both edits. Each row below covers four inputs in two orders. An interval entirely below 1 favors Mech. The last column keeps only such results where identical copies of **both** programs also passed the checks for position bias in both orders. A zero in that column means the checks did not clear any comparisons.

| Schedule | Window | Mech faster | C faster | Inconclusive | Mech wins clearing controls |
|---|---|---:|---:|---:|---:|
| Original mixed | Launch to exit | 4 | 4 | 0 | 0/8 |
| Grouped | Launch to exit | 8 | 0 | 0 | 4/8 |
| Original mixed | After startup | 7 | 0 | 1 | 0/8 |
| Grouped | After startup | 8 | 0 | 0 | 0/8 |

In the mixed after-startup comparison on the changed input with C first, the upper bound reached exactly 1. The earlier study recorded 8/8 in this window. This run has more comparisons in the simultaneous correction, a different order of visits and fresh measurements. Both studies remain available.

The four comparisons that cleared the checks all came from grouped launches. These are medians of paired Mech time divided by C time, with simultaneous 95% sign intervals across all 128 comparisons. Each order has 2,048 pairs.

| Input | Mech first | C first |
|---|---:|---:|
| Original | 0.97991× [0.97809, 0.98126] | 0.98486× [0.98365, 0.98649] |
| Blind B | 0.97888× [0.97739, 0.98003] | 0.98683× [0.98552, 0.98824] |

The grouped controls for the other two inputs were inconclusive for this build. Across **all four** Mech builds, 14 of 128 comparisons cleared the controls and favored Mech. The remaining 114 are unqualified. The builds share the same solver and inputs, so these are repeated measurements of related programs. The results describe these executables and this machine.

## Why the controls matter

With C first on the original input, Mech took a median **18.96 µs longer** under the mixed schedule and **36.17 µs less** under the grouped schedule. In the mixed schedule, when the right copy ran first, a second identical copy of C took 56.98 µs longer and a second identical copy of Mech took 60.58 µs longer. The corresponding grouped differences were 5.54 µs and 6.67 µs. These are paired differences. We left every observation unchanged.

The [plan published before collection](https://github.com/mech-lang/advent-of-code/blob/c4ab780f3387386121e5082619c9a16dc2c76ee9/concise/host-effects/PLAN.md) sets a 0.5% tolerance. Each control uses one program, one order and one input. Both the paired interval and the interval based on 64-round groups must lie inside [1/1.005, 1.005]. Both must fall outside on the same side to count as outside. All other outcomes are unresolved.

| Schedule | Window | Inside tolerance | Outside | Unresolved |
|---|---|---:|---:|---:|
| Mixed | Launch | 0 | 40 | 0 |
| Grouped | Launch | 30 | 0 | 10 |
| Mixed | After startup | 0 | 14 | 26 |
| Grouped | After startup | 0 | 0 | 40 |
| **Total** | | **30** | **54** | **76** |

The launch timer runs from immediately before process creation through waiting for exit. Each after-startup measurement uses a fresh process, sends one readiness byte and waits for consumption. It times the remaining input through receipt of the final answer byte. Grouping preserves the order within each window while reducing switches between windows.

## Isolating the two host changes

The [23-line solver](../../day-08/compact.mec) and its compiled object stayed identical. The [four builds](variants.json) varied whether the host reuses output space for a newline and whether it shares an allocator entry. Each passed 82 valid and four malformed cases. The two endpoints matched the previously published binaries byte for byte. The allocator change reduced executable size from 83,272 to 83,240 bytes in either newline configuration.

For every input, schedule, window and order we measured the effect of each change, their interaction and their combined effect across 16 matched passes. **All 128 intervals included 1.** Only eight of them cleared the checks on all five binaries. All eight came from the original input with grouped launches. The estimates below divide the time with an edit by the time without it, relative to the same C reference. The interaction measures how one edit changes the effect of the other.

| Effect | Mech first | C first |
|---|---:|---:|
| Newline | 1.00073× [0.99750, 1.00217] | 0.99882× [0.99610, 1.00289] |
| Allocator | 1.00087× [0.99645, 1.00292] | 0.99958× [0.99706, 1.00563] |
| Interaction | 1.00105× [0.99229, 1.00619] | 1.00024× [0.99318, 1.00669] |
| Both versus neither | 1.00092× [0.99397, 1.00435] | 0.99985× [0.99459, 1.00853] |

The 16-pass intervals use the minimum and maximum matched ratios after correction. This limits power to detect small effects. Consecutive observations may be correlated even after grouping. A change too small to resolve remains possible.

## Evidence and reproduction

The [M1](worker.json) ran all 1,152 visits in 1 hour 2 minutes. We retained 288 [preflight checks](preflight.ndjson), 1,179,648 measured observations and 18,432 warmups. The 16 files from [pass 1](pass-00.ndjson.gz) to [pass 16](pass-15.ndjson.gz) are lossless gzip shards. Their concatenated uncompressed SHA-256 is `6fe6fddd561755b1635708c5df546838af591cae78fb1ec5a270cc0a8a89e1ae`.

* [Mech/C comparisons](comparisons.csv) and [identical copies](controls.csv) include the raw, 64-round group and visit estimates. The `outcome` field describes the time interval alone. Use `decision` for results that incorporate the control checks.
* [Visit medians](visits.csv), [matched ratios by pass](contrasts.csv) and [edit effects](effects.csv) retain each order. A second calculation using contiguous pairs from the original stream and the staged visit plans agreed on all 4,608 visit ratios and 992 intervals. Both calculations use the same timing data.
* [Builds](../host_variants.py), [schedule](../host_study.py), [reporter](../host_report.py), [regression tests](../test_host_effects.py) and [replay instructions](REPLAY.md) cover verification and reproduction. The private kit passed all 288 untimed preflights after extraction on this M1. A second machine has yet to run this study.
