# Ordered integer keys on Apple M1

**All eight Day 1 comparisons with the previous compiler were inconclusive.** The [experiment](https://github.com/mech-lang/mech/commit/dd8a865a8a1564c15a459cb8e5fabb51df7c6ff6) stays on a separate branch. The [last comparison with the 22 peers](../field/TABLES.md) remains 339/352, including 30/32 on Day 1. These December 19, 2026 measurements provide no new comparison with C.

## End-to-end measurements

Each row compares the same submitted program and configuration with the [previous compiler](https://github.com/mech-lang/mech/commit/8558b5b2685daa33c22e2afaec169f5c23dd21b7). Smaller than one favors the candidate. Each ratio is the median of 1,024 paired ratios pooling both orders. Brackets give sign intervals corrected across the eight comparisons. Launch measures process start through exit. Resident uses the existing pipe protocol after readiness through receipt of the checked answers.

| Input | Launch | Resident |
|---|---:|---:|
| Original | 0.9988 [0.9938, 1.0028] | 0.9967 [0.9917, 1.0033] |
| Changed | 0.9992 [0.9943, 1.0050] | 1.0013 [0.9947, 1.0077] |
| A | 0.9965 [0.9899, 1.0015] | 0.9960 [0.9837, 1.0076] |
| B | 0.9999 [0.9931, 1.0047] | 0.9970 [0.9880, 1.0047] |

[All 16,448 processes including warmups](paired/samples.ndjson.gz) · [Unrounded times and bounds](comparisons.csv) · [Plan fixed before the application comparison](PLAN.md) · [Replay](REPLAY.md)

## What changed

When an unsigned set is backed by a bounded count index, the compiler can enumerate present keys by extracting the next set bit. The [candidate](source.patch) also tests a second method. Each group of eight counters produces an eight-bit mask. Its entry in an immutable 2 KiB table gives the occupied positions in increasing order and the number of positions to retain. Vector stores expand the offsets to 64-bit keys. Sparse groups and the final short output retain the scalar loop.

Each batch covers 32 counters. Vector stores require at least eight occupied positions and space for all 32 words. Each store advances by the actual population. The next store replaces its predecessor's padding. The compiler counted the same immutable counters when it allocated the result. The operation has no access to puzzle identities, a requested rank or sort keys.

[Line counts](lines.tsv) are +97/−10 in the compiler, +26/−1 in tests and zero in the runtime, shared libraries and 424 nonblank submission lines. All twelve [build identities](builds.json) retain their host hashes. Eleven executables are byte-identical to the previous builds. Day 1's object grew 4,800 → 7,472 bytes. Both linked files occupy 83,096 bytes [on disk](sizes.txt).

## Where the time went

The isolated test constructs an index, projects its ordered keys and looks up counts. It covers six lengths and eight distributions. Timings are warm repeated calls with the same data. The first two screens guided selection. The third row retests the selected implementation with module-owned, relocatable data on those same cases.

| Phase | Compared with previous emitter | Clear improvement | Inconclusive | Clear slowdown |
|---|---|---:|---:|---:|
| [First screen](screen-summary.csv) | eight4 | 33 | 8 | 7 |
| [Density checks](density-summary.csv) | pairs8 | 30 | 10 | 8 |
| [Candidate emitter](exact-summary.csv) | project | 30 | 9 | 9 |

The first screen exposed a 1.861× slowdown. Checking occupancy reduced the largest observed slowdown in the candidate test to 1.028×. All nine clear losses were 1–13 ns per call at the displayed precision. The best observed ratio was 0.594× on 2,048 values drawn from a 2,048-key domain. These were development workloads. All variants and warmups remain in the [first](screen.csv.gz), [second](density.csv.gz) and [candidate](exact.csv.gz) logs.

On instrumented Day 1 binaries, [all four intervals](probe-summary.csv) for key enumeration include parity. The medians moved from 1,000 to 1,042 ns, about one clock tick. The larger region between input EOF and publication improved by a paired median of 417–604 ns. These wrappers change code layout and execution costs. Neither the enumeration measurements nor the uninstrumented results establish that this patch accelerated Day 1. [All 1,056 traces](stamps.csv.gz) are included.

## Correctness and controls

* [Four direct tests](units.txt) passed. The candidate exercises every eight-bit mask at an unaligned destination, high unsigned keys, boundary populations and untouched output canaries.
* [Repository checks](checks.txt), [811 audit cases](additional.txt) and [48 retained cases](private.csv) passed. The old reserved inputs A and B are already known to this study.
* Two independent queries report an observed range and endpoint counts without sorting. [Counting all levels](readings.mec) changed object and executable. [Probing only endpoints](endpoints.mec) kept both hashes. The [seed](seed.txt) was drawn after pinning the [four executables](independent.json). All [768 runs](independent.csv) matched a Python counter on 192 cases. This is a development check. A reviewer-controlled holdout remains separate.
* [Negative controls](test_evidence.py) reject a changed plan, wrong answer, image swap, invalid timeline, zero or malformed index measurements, wrong arm and extra records.

The first development build failed on a store-offset type, and one probe aborted before the first observation because a bitcast lacked an explicit byte order. A scratch test file was truncated during setup. The first complete compiler build ran out of disk space. Initial query syntax and a tracing import collision also failed before measurement. The corrected builds and collection completed. No failed timing observations were dropped.
